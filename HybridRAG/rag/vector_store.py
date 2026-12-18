"""ベクトルストアAPIモジュール。

このモジュールは、ChromaDBを使用したベクトルデータベースの
登録、検索、更新、削除機能を提供します。
"""

from __future__ import annotations

import logging
import os
import shutil
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

import chromadb
from chromadb.api.models.Collection import Collection

# chromadb のバージョンによっては InternalError が存在しないため、
# その場合は汎用 Exception にフォールバックする。
try:  # pragma: no cover - バージョン依存の分岐
    from chromadb.errors import InternalError  # type: ignore
except (ImportError, AttributeError):  # モジュール自体が無い/属性が無い、両バージョンに対応
    InternalError = Exception  # type: ignore[misc,assignment]

from . import embedding
from .config import CHROMA_DIR

logger = logging.getLogger(__name__)

# 壊れた ChromaDB を見つけたとき、永続領域を消して作り直すかどうか（既定は無効）。
# 作り直すと登録済みの全文書のベクトルが消え、sqlite.db・graph.pkl と食い違う。
_AUTO_RESET_ENV = "RAG_CHROMA_AUTO_RESET_ON_ERROR"


def _auto_reset_enabled() -> bool:
    """``RAG_CHROMA_AUTO_RESET_ON_ERROR`` が真のときだけ自動で作り直す（既定は "0"）。"""
    return os.getenv(_AUTO_RESET_ENV, "0") not in {"0", "false", "False", ""}


def _looks_corrupted(error: Exception) -> bool:
    """HNSW の索引の破損とみなすエラーか。

    以前は検索と削除で ``"index"`` も見ていたが、多くのエラーの文面に出る語なので外した。
    """
    msg = str(error).lower()
    return "hnsw" in msg or "compaction" in msg


class ChromaStorageResetError(RuntimeError):
    """ChromaDB の永続領域を作り直したこと（ほかのストアと食い違ったこと）を知らせる例外。"""


@dataclass
class VectorRecord:
    """ベクトルDBに登録されている1チャンク分のレコード表現。

    Attributes:
        id: レコードの一意識別子（通常は ``document_id::chunk-{index}`` 形式）。
        text: チャンクのテキスト内容。
        metadata: メタデータの辞書（ファイル名、パス、種別など）。
        distance: 検索時の類似度距離（小さいほど類似度が高い）。
            Noneの場合は未設定。
    """

    id: str
    text: str
    metadata: Dict[str, Any]
    distance: Optional[float] = None


class VectorStoreAPI:
    """ChromaDB を用いたベクトル登録・検索・更新・削除のAPI。

    ベクトルは OpenAI 埋め込みで事前計算してから登録します。

    Attributes:
        EMBEDDING_BATCH_SIZE: 一度の埋め込みリクエストで処理する
            チャンク数の上限（デフォルト: 32）。
            トークン上限 300k を超えないよう、小さめに分割します。
    """

    # 一度の埋め込みリクエストで処理するチャンク数の上限
    # （トークン上限 300k を超えないよう、小さめに分割する）
    EMBEDDING_BATCH_SIZE: int = 32

    def __init__(
        self,
        collection_name: str | None = None,
        persist_directory: str | None = None,
    ) -> None:
        """VectorStoreAPIを初期化する。

        Args:
            collection_name: ChromaDBコレクション名。
                Noneの場合は環境変数 ``RAG_CHROMA_COLLECTION`` を参照し、
                未設定なら "rag_documents" を使用します。
            persist_directory: データベースの永続化ディレクトリ。
                Noneの場合は ``config.CHROMA_DIR`` を使用。
        """
        self._collection_name = collection_name or os.getenv("RAG_CHROMA_COLLECTION") or "rag_documents"
        self._persist_path = str(persist_directory or CHROMA_DIR)
        self._client = chromadb.PersistentClient(path=self._persist_path)
        self._collection: Collection = self._client.get_or_create_collection(name=self._collection_name)

    def _reset_chroma_storage(self) -> None:
        """ChromaDB永続領域を削除して作り直す（最後の手段）。

        Windows/Chroma/RustのHNSW周りで壊れた状態になることがあるため用意している。
        登録済みの全文書のベクトルが消えるので、``RAG_CHROMA_AUTO_RESET_ON_ERROR`` で
        明示的に有効にしたときだけ使う（``_reset_after_error``）。
        """
        try:
            shutil.rmtree(self._persist_path, ignore_errors=True)
        except Exception:
            # ignore_errors=True でも例外が出る場合があるため握る。
            # 削除しきれなくても後続の PersistentClient 生成を試みる価値があるため継続する。
            logger.warning(
                "ChromaDB永続領域の削除に失敗しました: %s", self._persist_path, exc_info=True
            )
        self._client = chromadb.PersistentClient(path=self._persist_path)
        self._collection = self._client.get_or_create_collection(name=self._collection_name)

    def _reset_after_error(self, op: str, error: Exception) -> None:
        """壊れたとみなした永続領域を作り直し、そのことを例外で知らせる。

        以前は作り直した後に操作をやり直して黙って続けていたため、ほかの文書のベクトルが
        消えたことに気づけなかった。

        Raises:
            ChromaStorageResetError: 必ず送出する。
        """
        logger.warning(
            "chroma.%s_failed_resetting",
            op,
            extra={"event": f"chroma.{op}_failed_resetting", "error": str(error), "persist_path": self._persist_path},
        )
        self._reset_chroma_storage()
        raise ChromaStorageResetError(
            f"ChromaDB が壊れていたため永続領域を作り直しました（{op} の失敗: {error}）。"
            "登録済みの全文書のベクトルが失われ、sqlite.db・graph.pkl と食い違っています。"
            "全文書を索引し直してください。"
        ) from error

    # -------- ベクトル登録 --------
    def embed_chunks(self, texts: Sequence[str]) -> List[List[float]]:
        """登録するチャンクの埋め込みを、``EMBEDDING_BATCH_SIZE`` 件ずつ求める（登録はしない）。"""
        out: List[List[float]] = []
        batch_size = self.EMBEDDING_BATCH_SIZE
        for start in range(0, len(texts), batch_size):
            out.extend(embedding.embed_texts(list(texts[start:start + batch_size])))
        return out

    def register_texts(
        self,
        *,
        document_id: str,
        texts: Sequence[str],
        base_metadata: Optional[Dict[str, Any]] = None,
        per_chunk_metadata: Optional[Sequence[Dict[str, Any]]] = None,
        embeddings: Optional[Sequence[Sequence[float]]] = None,
    ) -> List[str]:
        """
        複数チャンクのテキストをベクトル化し、コレクションに登録する。

        先にすべてのチャンクの埋め込みを求めてから登録するので、埋め込みが途中で失敗しても
        何も登録しない。登録の途中で失敗したら、登録した分を消してから例外を送出する
        （以前は束ごとに埋め込んで登録し、k 番目の束で失敗するとそれより前の束が残っていた。
        Rust の移植の PYTHON_ISSUES.md の P-3）。

        Args:
            document_id: 元ファイルを識別するID（パスなど）
            texts: チャンク済みテキスト群
            base_metadata: 全チャンク共通で付与するメタデータ
            per_chunk_metadata: 各チャンクに付与する追加メタデータ。
                ``texts`` と同じ長さのシーケンスを想定します。
            embeddings: 求め済みの埋め込み（``embed_chunks`` の結果）。``None`` ならここで求める。

        Returns:
            登録されたレコードIDのリスト
        """
        if not texts:
            return []

        if per_chunk_metadata is not None and len(per_chunk_metadata) != len(texts):
            raise ValueError(
                f"per_chunk_metadata length mismatch: {len(per_chunk_metadata)} != {len(texts)}"
            )

        ids = [f"{document_id}::chunk-{i}" for i in range(len(texts))]
        metadatas: List[Dict[str, Any]] = []
        base_metadata = dict(base_metadata or {})
        base_metadata.setdefault("document_id", document_id)

        for i, _text in enumerate(texts):
            md = dict(base_metadata)
            md["chunk_index"] = i
            if per_chunk_metadata is not None:
                md.update(dict(per_chunk_metadata[i]))
            metadatas.append(md)

        # 大きなドキュメントでも OpenAI の max_tokens_per_request を超えないよう、
        # 複数回に分けて埋め込みリクエストを行う（embed_chunks）。
        if embeddings is None:
            embeddings = self.embed_chunks(texts)
        if len(embeddings) != len(texts):
            raise ValueError(f"embeddings length mismatch: {len(embeddings)} != {len(texts)}")

        # 同じ ID のベクトルが残っていれば先に消す。Chroma の add は既にある ID を黙って飛ばすので、
        # 前に途中で落ちたときのベクトルが、ファイルが変わっても残っていた（P-3）。呼び出し元
        # （index_document）は、その文書が索引に無いことを確かめてから呼ぶので、残っているのは
        # どのチャンクにも対応しないベクトルだけ。
        self.delete(ids)

        def _do_add() -> None:
            batch_size = self.EMBEDDING_BATCH_SIZE
            for start in range(0, len(texts), batch_size):
                end = start + batch_size
                self._collection.add(
                    ids=ids[start:end],
                    documents=list(texts[start:end]),
                    metadatas=metadatas[start:end],
                    embeddings=[list(e) for e in embeddings[start:end]],
                )

        try:
            _do_add()
        except InternalError as e:
            if _auto_reset_enabled() and _looks_corrupted(e):
                self._reset_after_error("add", e)
                raise
            self._discard_after_failed_add(document_id, ids)
            raise
        except Exception:
            self._discard_after_failed_add(document_id, ids)
            raise

        return ids

    def _discard_after_failed_add(self, document_id: str, ids: List[str]) -> None:
        """登録の途中で失敗したとき、登録した分を消す（消すのに失敗したらログだけ残す）。"""
        try:
            self.delete(ids)
        except Exception:  # noqa: BLE001
            # 元の例外を送出するのが優先。ここでの失敗は「追加の障害」としてログに残す
            logger.exception(
                "vector_store.register_rollback_failed",
                extra={"event": "vector_store.register_rollback_failed", "document_id": document_id},
            )

    # -------- ベクトル検索 --------
    def search(
        self,
        query_text: str,
        *,
        top_k: int = 10,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[VectorRecord]:
        """クエリテキストに対するベクトル検索を実行する。

        Args:
            query_text: 検索クエリのテキスト。
            top_k: 返す結果の最大件数（デフォルト: 10）。
            where: メタデータによるフィルタ条件（オプション）。

        Returns:
            List[VectorRecord]: 検索結果のリスト。距離の昇順でソートされます。

        Example:
            >>> store = VectorStoreAPI()
            >>> results = store.search("サンプルクエリ", top_k=5)
            >>> print(len(results))
            5
        """
        # 単一クエリでも embed_texts を使う（テスト時の monkeypatch と次元整合を保つため）。
        # embed_texts は内部で embed_text（LRUキャッシュ）を使うため、性能面でも問題ない。
        query_embedding = embedding.embed_texts([query_text])[0]

        def _do_query() -> List[VectorRecord]:
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
            )

            ids = results.get("ids", [[]])[0]
            documents = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            records: List[VectorRecord] = []
            for _id, doc, md, dist in zip(ids, documents, metadatas, distances):
                records.append(
                    VectorRecord(
                        id=_id,
                        text=doc,
                        metadata=md or {},
                        distance=dist,
                    )
                )
            return records

        try:
            return _do_query()
        except InternalError as e:
            if _auto_reset_enabled() and _looks_corrupted(e):
                self._reset_after_error("search", e)
            raise

    # -------- ベクトル更新 --------
    def update_text(
        self,
        record_id: str,
        new_text: str,
        new_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """既存レコードのテキスト・メタデータを更新する。

        Args:
            record_id: 更新対象のレコードID。
            new_text: 新しいテキスト内容。
            new_metadata: 新しいメタデータ（オプション）。
                Noneの場合はメタデータは更新されません。

        Raises:
            Exception: レコードが見つからない場合、または更新に失敗した場合。
        """
        new_emb = embedding.embed_text(new_text)
        md = new_metadata or {}

        self._collection.update(
            ids=[record_id],
            documents=[new_text],
            metadatas=[md] if md else None,
            embeddings=[new_emb],
        )

    # -------- ベクトル削除 --------
    def delete(self, record_ids: Iterable[str]) -> None:
        """指定したIDのレコードを削除する。

        Args:
            record_ids: 削除対象のレコードIDのイテラブル。

        Example:
            >>> store = VectorStoreAPI()
            >>> store.delete(["doc1::chunk-0", "doc1::chunk-1"])
        """
        ids = list(record_ids)
        if not ids:
            return
        
        def _do_delete() -> None:
            self._collection.delete(ids=ids)
        
        try:
            _do_delete()
        except InternalError as e:
            if _auto_reset_enabled() and _looks_corrupted(e):
                self._reset_after_error("delete", e)
            raise



