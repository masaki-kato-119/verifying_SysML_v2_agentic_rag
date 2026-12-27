// SysMLMin.g4
//
// SysML v2の全構文を網羅する文法ではなく、実務でよく使われる構文を優先して
// 段階的に広げている。各規則には、参照した公式文法
// （Systems-Modeling/SysML-v2-Pilot-Implementation の KerML.xtext / SysML.xtext）の
// 対応規則名をコメントで残す（そのまま転記はせず、素のANTLR4構文に書き直している）。

grammar SysMLMin;

// KerML.xtext の `RootNamespace`（`start: top_level_stmt*` に相当）を反映。
// .sysml ファイルそのものが暗黙のルート名前空間であり、`package { }` で
// 包む必要はない（`private import ...;` などがファイル先頭に直接書けるのはこのため）。
model
    : topLevelElement* EOF
    ;

// package はネスト可能（bodyが再び topLevelElement* を持つ）。
topLevelElement
    : packageDef
    | packageBodyElement
    ;

// LibraryPackage修飾子（KerML.xtext PackageDeclaration相当）。公式標準ライブラリの
// 全ファイルが `standard library package X { ... }` から始まり、他に
// `library package X { ... }` の形も実在する（公式SysML v2 Pilot
// Implementationのsysml.libraryで確認済み）。
// `standard library package <USCU> USCustomaryUnits { ... }`のように、
// packageもKerMLのShortName注釈（attributeUsageと同じ仕組み）を
// 取りうる（公式コーパスで1件）。
// `package 'Application Layer';`（DependencyTest.sysml）のように、本体
// `{}`を持たない、フォワード宣言/空パッケージ宣言もある（2026-08-28、
// 730件パース失敗の要因分析で発見）。
packageDef
    // `private package C1 { ... }`（パッケージの中のパッケージに可視性。KerML の Import_All などで実測）
    : visibilityIndicator? ('standard')? ('library')? 'package' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName ( '{' topLevelElement* '}' | ';' )
    ;

packageBodyElement
    : partDef
    | partUsage
    | attributeUsage
    | attributeDef
    | itemDef
    // `abstract item items : Item[0..*] nonunique :> objects { doc ... }`
    // （Items.sysml）のように、`itemUsage`はpackage直下にも書ける。
    | itemUsage
    | enumDef
    // `enum color : ColorKind;`（EnumerationTest.sysml）のように、
    // package直下にもenumUsage（`enum def`ではなく`enum`単体キーワード
    // で既存のenum定義から値を導入する形）が書ける（2026-08-29、730件
    // ベースライン154件エラー要因分析で発見）。
    | enumUsage
    | typeDef
    | featureDef
    | actionDef
    // `abstract flow def MessageAction :> Action, Link { ... }`（Flows.sysml）。
    | flowDef
    | requirementDef
    // `requirement originalRequirements[*] { ... }`（DerivationConnections.sysml）
    // のように、パッケージ直下の裸のrequirement/concern usageも存在する。
    | requirementUsage
    | concernDef
    | concernUsage
    | stateDef
    // `abstract state stateActions: StateAction[0..*] nonunique :> actions
    // { doc ... }`（States.sysml）のように、`stateUsage`はpackage直下にも
    // 書ける。
    | stateUsage
    | connectUsage
    | connectionUsage
    | portDef
    // `abstract port ports : Port[0..*] nonunique :> objects { doc ... }`
    // （Ports.sysml）のように、`portUsage`はpackage直下にも書ける。
    | portUsage
    | importStmt
    | exposeStmt
    | interfaceDef
    | interfaceUsage
    | connectionDef
    | allocationDef
    | allocationUsage
    // `abstract message messages: Message[0..*] ... { ... }`（Flows.sysml）。
    | messageUsage
    // `abstract flow flows: Flow[0..*] nonunique :> messages,
    // flowTransfers { ... }`（Flows.sysml）のように、`flowUsage`は
    // package直下にも書ける。
    | flowUsage
    | activityDef
    | calculationDef
    | calculationUsage
    | constraintDef
    | constraintUsage
    | assertConstraintUsage
    | satisfyRequirementUsage
    | verifyRequirementUsage
    | requireUsage
    | caseDef
    | caseUsage
    | analysisCaseDef
    | analysisCaseUsage
    | verificationCaseDef
    | verificationCaseUsage
    | useCaseDef
    | useCaseUsage
    | includeUseCaseUsage
    | viewDef
    | viewUsage
    | viewpointDef
    | viewpointUsage
    | renderingDef
    | renderingUsage
    | metadataDef
    | metadataUsage
    | commentStmt
    | documentationStmt
    | textualRepresentationStmt
    | bindingConnector
    | successionStmt
    | actionUsageStmt
    // `perform b;`・`perform b.a;`（ActionUsage_invalid.sysml、package
    // トップレベル直下）のように、performActionStmtはpartBodyElement内
    // には登録済みだがpackageBodyElementには未登録だった（2026-09、
    // 参照実装比較レポートで発見）。
    | performActionStmt
    | dependencyStmt
    | eventOccurrenceUsageStmt
    | exhibitStateUsageStmt
    | portionUsageStmt
    | occurrenceDef
    | occurrenceUsage
    | individualDef
    | individualUsage
    | interactionDef
    | bareDocComment
    | aliasStmt
    // `ref annotatedRef { metadata Important { ... } }`（comprehensive_data_loss.sysml、
    // MetadataTest.sysml）のように、型キーワード（part/item等）を伴わない
    // 裸のfeatureUsage（`ref NAME { ... }`）もpackage直下に書ける
    // （2026-08-28、730件回帰チェックで発見。これまでpartBodyElement内にしか
    // 登録されておらず、package直下では構文エラーになっていた）。
    | featureUsage
    // `actor Doctor;`（EIT_System_Use_Cases.sysml）のように、actorUsageは
    // package直下にも直接書けることがある（partBodyElement側のコメントで
    // 「常に他のcase/analysis/requirement等定義の本体内にネストして使われ、
    // 公式コーパスに例外なし」としていたが、この反例が見つかった。
    // 2026-08-29、add_bare_include_shorthand対応中に連鎖的に発見）。
    | actorUsage
    // `package 'Safety Features' { public import vehicle::**; filter @Safety; }`
    // （Filtering Example-1.sysml）のように、`filterStmt`はview/viewpoint
    // 本体（partBodyElement経由）だけでなく、パッケージ本体直下にも単独で
    // 書ける（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
    | filterStmt
    | actionParameter
    | connectionEndMember
    | successionUsage
    | bareIncludeStmt
    ;

// 宣言の、名前より後ろの部分（KerML.xtext の FeatureSpecializationPart と ValuePart）。参照実装では、どの種類の
// 宣言にも同じ書き方ができる: 多重度（名前・型・`:>` のどれの後ろでもよい）、`:>` など、型、値（`= x`・`:= x`・
// `default x`）。以前は種類ごとに書いていて、一部の種類で正しい書き方を構文エラーにしていた（2026-12-27）。
// 1 つの規則にまとめるのは、そろえるためと、速さのため（種類ごとに写すと、名前の後に来うる場所が増え、
// 予測の計算が増える。初回のパースが約 2 倍遅くなった）。ラベルは visit() が宣言の文脈へ写す。
featureTail
    : preMult=multiplicitySpec?
      (preKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') preTarget+=namespacePathList)*
      midMult=multiplicitySpec?
      ((':' | 'defined' 'by') conjugated='~'? typeRef=namespacePath (',' extraTypeRefs+=namespacePath)*)?
      postMult=multiplicitySpec?
      (postKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList)*
      lateMult=multiplicitySpec?
      ( 'default' ('=' | ':=')? defaultValue=expression | ('=' | ':=') value=expression )?
    ;

// featureTail と同じで、`specializes` も書ける（case・use case・view など）。
caseTail
    : preMult=multiplicitySpec?
      (preKind+=('specializes' | ':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') preTarget+=namespacePathList)*
      midMult=multiplicitySpec?
      ((':' | 'defined' 'by') conjugated='~'? typeRef=namespacePath (',' extraTypeRefs+=namespacePath)*)?
      postMult=multiplicitySpec?
      (postKind+=('specializes' | ':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList)*
      lateMult=multiplicitySpec?
      ( 'default' ('=' | ':=')? defaultValue=expression | ('=' | ':=') value=expression )?
    ;

// featureTail から値を除いたもの（参照実装は `allocation a = x;` を受け付けない）。
allocationTail
    : preMult=multiplicitySpec?
      (preKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') preTarget+=namespacePathList)*
      midMult=multiplicitySpec?
      ((':' | 'defined' 'by') conjugated='~'? typeRef=namespacePath (',' extraTypeRefs+=namespacePath)*)?
      postMult=multiplicitySpec?
      (postKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList)*
      lateMult=multiplicitySpec?
    ;

// --- dependency (8.2.2.3) ------------------------------------------------------
// `dependency A to B;`・`dependency D from A to B;`のいずれも受理する。
// visitor側でidentification（`D`部分）は無視する。
// client/supplier参照は`::`区切り（他パッケージ参照）を伴うことがある
// （例: `dependency '意図しない車線逸脱の予防' to '事故の予防'::'車線逸脱
// による事故の予防';`、adas-sysmlv2-main）ため、`.`/`::`両方を受理できる
// `namespacePathList`を使う（単一セグメント名の出力は不変）。
// `#Type`プレフィックスメタデータ注釈（PrefixMetadataMember、8.2.2.9）。
// 公式コーパスでは`#refinement dependency X to Y;`のように`dependency`文の
// 前に付く形が圧倒的多数（apollo-11-sysml-v2だけで300件超）。他の宣言
// （enum/attribute/part/connect等）にも同様に付きうるが、まずは実際の
// 出現頻度が最も高いdependencyStmtに限定して対応する（2026-08-28、
// 参照実装比較レポートP0-4で発見。他の宣言への拡張は別タスクで追う）。
prefixMetadataAnnotation
    : '#' namespacePath
    ;

// `dependency from 'System Assembly'::'Computer Subsystem' to
// 'Software Design';`（Dependency Example.sysml）のように、名前を省略した
// 無名dependency文にも`from`節が付く（名前と`from`が常にペアという
// 従来の前提を外し、両者を独立に任意とする。2026-08-28、730件パース失敗の
// 要因分析で発見）。
// `dependency DependsOnBaseArchitecture from DSRE to DSBA { doc /* ... */ }`
// （The-SysMLv2-Book-DroneSystemModel-Example.sysml）のように、末尾が
// `;`単一ではなく他の多くの規則と同様の`{ ... }`本体形も取りうる
// （2026-09、参照実装比較レポートで発見）。
dependencyStmt
    : prefixMetadataAnnotation* 'dependency' simpleName? 'from'? clients=namespacePathList 'to' suppliers=namespacePathList ( partBody | ';' )
    ;

// --- event occurrence usage (8.2.2.9) -------------------------------------------
// `_collect_symbols`にも`event_occurrence_usage`のシンボル収集対象が無いため、
// 対応する`_check_event_occurrence_usage`（linter.py:1496）は現状発火しない。
// `event occurrence zeroCrossingEvents[0..*] : ZeroCrossingEventDef
// { /* ... */ }`（StateSpaceRepresentation.sysml）・`in event occurrence
// sourceEvent [1] default thisConnection.start { doc /* ... */ }`
// （Flows.sysml、メッセージ接続本体内にネスト）のように、direction接頭辞・
// 多重度・型節・default節・bodyを持つ。実際のコーパスでは「名前[多重度] :
// 型」の順（itemUsage等の「: 型 多重度」とは逆順）のため、多重度を
// type節より先に置く。package直下だけでなくpartBodyElementにも登録する
// （action/flow本体内にもネストしうるため）。
// `then event occurrence sensedSpeedReceived;`（Event Occurrence
// Example.sysml）のように、succession先としてevent occurrenceを
// インライン宣言する形も広く使われるため、flowControlNodeと同じ`isThen`
// 先頭修飾子を追加する（2026-08-28、730件パース失敗の要因分析で発見）。
// `event publish_source_event = publish_message.start;`
// （ServerSequenceModelOutside.sysml）のように、`occurrence`キーワードを
// 省略した裸形もある。同ファイルには`event occurrence :>>
// subscribe_target_event = subscribe_message.done;`という、名前を持たず
// `:>>`redefine節（値束縛リデファイン文と同型）と`=`値代入を同時に
// 持つ形もあるため、redefine節・`=`値代入も併せて追加する
// （2026-08-29、235件パース失敗の要因分析で発見）。
// `event producerBehavior.publish[1] :>> publish_source_event;`
// （ServerSequenceOutsideRealization-3.sysml）のように、名前スロットが
// ドット区切りのフィーチャーチェーンパスを取ることがある（従来は単一
// `simpleName`のみで、connect/flow等と同じ`qualifiedName`に揃える。
// 2026-08-29、add_flowusage_named_bare_from_to_form対応中に連鎖的に発見）。
// 同じ行で多重度`[1]`がredefine節`:>>`より先に置かれる（従来の規則は
// redefine節を多重度より先に置く順序のみ対応しており、この語順を
// 受理できなかった。名前のドット区切り対応と同時に発見した同一構文の
// 語順ギャップのためこのタスクでまとめて対応する）。
// `event driver::setSpeedSent;`（Interaction Realization-2.sysml）の
// ように、名前スロットが'::'区切りの参照を取ることがある（従来
// `qualifiedName?`（'.'区切りのみ）だった。他の多くの規則と同じ
// `namespacePath`に置き換え、型節と衝突しないよう専用ラベルを付ける。
// 2026-09、参照実装比較レポートで発見）。
eventOccurrenceUsageStmt
    : isThen='then'? visibilityIndicator? direction? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'event' (isOccurrence='occurrence' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? | name=namespacePath)
      featureTail
      ( partBody | ';' )
    ;

// --- exhibit state usage (8.2.2.18) ---------------------------------------------
// 構文的完全性のためのみ実装。linter.py側に対応するチェック関数は無い。
// `exhibit state 'vehicle states': 'Vehicle States';`（5-State-based
// Behavior-1a.sysml）のように型節（`: Type`）を伴うことがある
// （2026-08-28、参照実装比較レポートP1-2で発見）。
// `exhibit state vehicleStates parallel { state s1; ... }`
// （VehicleModel_2_Simplified.sysml等、実コーパスで6件超）のように、
// 本体（stateBodyElement*）・`parallel`修飾子のいずれも持ちうる
// （2026-08-28、state parallel修飾子の調査で発見。以前は`;'`終端のみで
// 本体を一切持てなかった）。
// `exhibit vehicleStates { ... }`（State Exhibition Example.sysml）・
// `exhibit MiningFrigate::miningFrigatesStates { ... }`（Domain.sysml）・
// `exhibit 'vehicle states' :>> VehicleA::'vehicle states' { ... }`
// （5-State-based Behavior-1.sysml）のように、`state`キーワードを省略した
// 裸形（参照は`.`/`::`混在のnamespacePath、redefine節も持ちうる）もある
// （2026-08-29、235件パース失敗の要因分析で発見）。
// `exhibit state vehicleStates redefines vehicleStates;`（SysML v2 Spec Annex A
// SimpleVehicleModel.sysml:573・Annex_A_VehicleViews.sysml:169 等、OMG公式サンプル）
// のように、`state`キーワード付きの形もredefine節を持ちうる。裸形（第2代替）には
// 既にあったのに`state`付き（第1代替）には無いという実装の非対称性だった
// （2026-09-04、比較レポートv2 §v2-4 E1。参照実装は該当4ファイルすべてで
// 構文エラー0件＝この構文を受理することを確認済み）。
exhibitStateUsageStmt
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'exhibit' 'state' simpleName?
      featureTail
      isParallel='parallel'? ( stateBody | ';' )
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'exhibit' ref=namespacePath
      featureTail
      isParallel='parallel'?
      ( stateBody | ';' )
    ;

// --- portion usage: snapshot/timeslice (8.2.2.9) --------------------------------
// 構文的完全性のためのみ実装。linter.py側に対応するチェック関数は無い。
// 当初は`kind simpleName ';'`のみの簡略形だったが、`Time Slice and
// Snapshot Example.sysml`（公式コーパス）に見られる以下の形を受理できな
// かったため拡張した（2026-08-28、参照実装比較レポートP0-2で発見）:
//   snapshot delivery { attribute deliveryDate : Date; }   -- 本体
//   then timeslice ownership[0..*] ordered { ... }         -- then連鎖+多重度+ordered+本体
//   snapshot sale = start;                                 -- 値代入
// `then`はoccurrenceUsage自体の連鎖宣言（`then timeslice X { ... }`が
// 「直前の要素からの遷移であると同時にXを新規宣言する」という複合文）を
// 表すプレフィックスで、bareThenStmt（既存要素への参照のみ）とは別に
// portionUsageStmt自身が持つ。`ordered`/`nonunique`はmultiplicitySpec
// （8.2.2.6.6）が既に対応済みのため追加の規則は不要。
portionUsageStmt
    // `timeslice item UnitedStatesWhenJohnIsPresident[*] : UnitedStates
    // { ... }`（JohnIndividualExample.sysml）のように、`snapshot`/
    // `timeslice`キーワードの直後に`item`等のusage種別キーワードが続く
    // ことがある（2026-08-28、730件パース失敗の要因分析で発見）。
    // `individual snapshot s : Ind;`・`individual timeslice t3 :> ind;`
    // （OccurrenceTest.sysml）のように、`individual`先頭修飾子も持ちうる
    // （occurrenceDef/partDef等と同じ設計。2026-08-29、730件ベースライン
    // 154件エラー要因分析で発見）。
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? kind=('snapshot' | 'timeslice') prefixMetadataAnnotation* ( subLead=('perform' | 'exhibit' | 'assert' | 'event')? subKind=('item' | 'part' | 'action' | 'attribute' | 'state' | 'port' | 'constraint' | 'requirement' | 'concern' | 'calc' | 'case' | 'analysis' | 'verification' | 'view' | 'viewpoint' | 'rendering' | 'connection' | 'interface' | 'allocation' | 'occurrence' | 'flow' | 'message') | subLead='include'? kindUse='use' 'case' )? simpleName?
      // `snapshot missionSystemAtIngress :> apollo11MissionSystem { ... }`
      // （Apollo11MissionExecutionPackage.sysml）のように、occurrenceUsage
      // と同様のredefine節（`:>`/`:>>`/subsets/redefines）を持ちうる。
      // P0-2対応時に本体・多重度・値代入・then連鎖は追加したがこの節を
      // 見落としていた（2026-08-28、730件回帰チェックで発見）。
      // `snapshot groundSystemAtIngress :> context : Apollo11MissionContext
      // { ... }`のように、redefine節の後に型節も持ちうる。
      // `timeslice asPresident : Person [0..*] { ... }`
      // （JohnIndividualExample.sysml）のように、型節の後にも多重度が
      // 付きうる（partUsage/actionUsageStmtと同型のpreMult/postMult順序、
      // 2026-08-28、730件パース失敗の要因分析で発見）。
      // `snapshot leftFrontWheel_t0 : Wheel_1 :>> leftFrontWheel;`
      // （Individuals and Roles-1.sysml）のように、型節・多重度の後にも
      // redefine節を持ちうる（従来型節の前(preKind、旧postKindラベル)
      // にしか無かった。2026-09、参照実装比較レポートで発見）。
      featureTail
      ( memberBody | ';' )
    // `snapshot connection c connect a to b;`・`timeslice flow of T from a.x to b.y;`（端を持つ接続。参照実装は受け付ける。2026-12-28）
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? portion=('snapshot' | 'timeslice') portionConnector
    ;

portionConnector
    : connectUsage | connectionUsage | interfaceUsage | allocationUsage | flowUsage | messageUsage
    ;

// --- occurrence def / occurrence usage / individual def / individual usage (8.2.2.9) --
// 公式仕様通りの単一`def`形で実装する（`occurrence def X;`/
// `individual def X;`）。
//
// `_collect_symbols`（linter.py:167）のシンボル収集whitelistには
// `occurrence_def`/`individual_def`/`occurrence_usage`のいずれも含まれて
// いないため、対応する`_check_occurrence_definition`/
// `_check_individual_definition`/`_check_occurrence_usage`
// （linter.py:1432-1494、`_check_occurrence_advanced_rules`経由）は
// いずれも現状発火しない（event_occurrence_usageと同種のlinter.py側の
// 制約）。
// `individual occurrence def IO2 { ... }`（IndividualTest.sysml）のように、
// `individual`は独立構文（individualDef）だけでなく、occurrence/item/part/
// actionの各defの直前に付くプレフィックス修飾子としても使われる
// （2026-08-28、参照実装比較レポートP0-3で発見）。
occurrenceDef
    // `#project occurrence def <PRJ> 'Delivery Drone Project' { ... }`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'occurrence' 'def'
      ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `abstract constant ref occurrence causes[1..*] :>> causes :> participant
// { ... }`（CausationConnections.sysml）・`ref occurrence :>> Action::this,
// actions::this, subperformances::this = (that as Action).this { ... }`
// （Actions.sysml）・`in occurrence terminatedOccurrence[1] { ... }`/
// `in occurrence terminatedOccurrence default that as Occurrence { ... }`
// （Actions.sysml、action def本体内にネスト）のように、direction接頭辞・
// constant修飾子・ref修飾子・名前省略・postKind redefineリスト・`=`値
// 代入・default節を持つ（他のusage規則と同型の設計）。`packageBodyElement`
// だけでなく`partBodyElement`にも登録する（action本体内にもネストしうる
// ため）。
// `ref occurrence occ1 : Occ;`/`occurrence situations : Situation[*]
// nonunique;`（OccurrenceTest.sysml/Model Library Example.sysml）のように、
// occurrenceUsageは型節`: Type`を全く持っていなかった（2026-08-28、730件
// パース失敗の要因分析で発見）。itemUsageと同じ`typeRef=namespacePath`
// パターンを追加する。
// `occurrence twoTypes: PartDef, Real;`（OccurrenceUsage_invalid.sysml）の
// ように、型節がカンマ区切りの複数型を取ることがある（calculationUsageと
// 同じ理由。2026-08-28、730件パース失敗の要因分析で発見）。
// `individual occurrence ind : Ind, Occ { ... }`（OccurrenceTest.sysml）の
// ように、`individual`先頭修飾子も持ちうる（occurrenceDef/partDef等と
// 同じ設計。2026-08-29、730件ベースライン154件エラー要因分析で発見）。
// `#cause occurrence 'battery depleted' { ... }`（14c-Language
// Extensions.sysml）のように、`#Type`前置メタデータ注釈を持つことがある
// （2026-08-29、add_occurrenceusage_itemdef_prefix_metadata対応中に発見）。
occurrenceUsage
    // `ref occurrence project :>> this : Project;`（型の前の再定義）・`occurrence xs[*] : X;`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : isThen='then'? visibilityIndicator? direction? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'occurrence' simpleName?
      featureTail
      ( partBody | ';' )
    ;

// IndividualDefinitionのEmptyMultiplicityMember（`[]`、上下限を持たない
// 明示的な空の多重度）は省略可能にしてある。`individual def IO1;`のように
// `[]`を省かった公式コーパス実例が存在し、必須にしていた頃は
// IndividualTest.sysmlの1行目でパース自体が失敗していた（2026-08-28、
// 参照実装比較レポートP0-3）。既存のmultiplicityBracketは上下限の記述を
// 必須とするため再利用せず、空の`[]`をこの規則専用に直接書く。
//
// 2026-09-07に参照実装(jar 0.61.0)へ問い合わせて分かったこと: 参照実装は
// `individual def X[];`も`individual def X[1];`も`no viable alternative at
// input '['`で拒否する。**定義に多重度を書くこと自体ができない**。つまり
// `emptyMult`を受理するこの規則は参照実装より緩く、省略形こそが唯一の
// 正しい形である。当時ここが根拠として挙げていた
// `_check_individual_definition`（「多重度が無ければLintIssue」）は、
// まさにその唯一の正しい形を落としていたため削除した。
individualDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? prefixMetadataAnnotation* 'individual' postAnnotations+=prefixMetadataAnnotation* 'def' simpleName? inheritanceClause? (emptyMult='[' ']')? ( partBody | ';' )
    ;

// `individual two_types : A_1, B_1;`（IndividualUsage_Invalid.sysml）の
// ように、型節がカンマ区切りの複数型を取ることがある（calculationUsageと
// 同じ理由。2026-08-28、730件パース失敗の要因分析で発見）。
// `individual reference : 'Temporal-Spatial Reference_ID1' { ... }`
// （6-Individual and Snapshots.sysml）のように、型節がQUOTED_NAMEを取る
// ことと、`;`終端だけでなく本体`{}`も持ちうることの両方が未対応だった
// （2026-08-28、730件パース失敗の要因分析で発見）。
// `individual testSystem : TestSystem :> massVerificationSystem { ... }`
// （9-Verification-simplified.sysml）・`ref individual :>>
// vehicleUnderTest : TestVehicle1 :> vehicle1_c2 { ... }`（同）・
// `individual leftFrontWheel_t0 : Wheel_1 :>> leftFrontWheel;`
// （IndividualUsage.sysml）のように、他の多くのusage規則（port/occurrence
// 等）と同じ`ref`修飾子・名前省略・redefine節（preKind/postKind、`:>`/
// `:>>`/subsets/redefines）一式を欠いていた（2026-08-29、730件
// ベースライン154件エラー要因分析で発見）。
individualUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? 'individual' prefixMetadataAnnotation* simpleName?
      featureTail
      ( partBody | ';' )
    ;

// --- interaction / sequence diagram notation ---------------------------------
// SysML v2のInteraction/Sequence Diagram記法（`interaction def 'Coffee
// Brewing Sequence' { ... participant ... ; message ... from ... to ...;
// fragment alt X { operand when cond { ... } operand else { ... } } }`）の
// うち、実際に使われている範囲（パラメータ・participant・message・
// fragment/operand）のみ実装する。linter.py側に対応するチェック関数は
// 無い（構文的完全性のみ）。
interactionDef
    : isAbstract='abstract'? prefixMetadataAnnotation* 'interaction' 'def' simpleName inheritanceClause? ( '{' interactionBodyElement* '}' | ';' )
    ;

interactionBodyElement
    : actionParameter
    | participantMember
    | messageStmt
    | fragmentStmt
    ;

participantMember
    : 'participant' simpleName ':' ID ';'
    ;

// kindは"alt"/"par"/"opt"等を想定するが、予約語化せず任意のIDを許容する
// （将来の拡張・誤字を過度に制限しないため）。
fragmentStmt
    : 'fragment' kind=ID simpleName? '{' operandBlock+ '}'
    ;

operandBlock
    : 'operand' ( 'when' guard=expression | 'else' )? '{' interactionBodyElement* '}'
    ;

// --- comment / documentation / textual representation (8.2.2.4.2, 8.2.2.4.3) ---
// `_check_comment_stmt`/`_check_documentation_stmt`/`_check_textual_representation_stmt`
// （linter.py）が読む `identification`/`body`/`language` フィールドに合わせる。
// `identification` は `{"type": "identification", "name": str}` 形。
// `locale` 節は未対応（`_is_valid_locale_string` の検証対象になるため、
// 実装しても実質的な価値が低いと判断）。
//
// documentationStmt の simpleName（identification）は仕様上任意であり、公式
// SysML v2標準ライブラリはほぼ全ての要素で名前無しの `doc /* ... */` を使う。
// requirementBodyElement 内の名前無しdocMember（`doc` DOC_COMMENT）とは
// 同じAST形状（type:"documentation", identification/body）に統一しており、
// docMemberの出力も同じ _check_documentation_stmt でチェックできる。
// `comment cmt_cmt about cmt /* ... */`・`comment about C /* ... */`
// （Comments.sysml/CommentTest.sysml）のように、コメント対象を明示する
// `about`節を持つことがある。`locale`節（下記）も同時に持てる
// （`comment about CommentTest locale "en_US" /* ... */`）
// （2026-08-28、参照実装比較レポートP1-5で発見）。
// `comment about Person, Container /* ... */`（dfa-coverage-advanced.sysml）
// のように、`about`節がカンマ区切りの複数対象を取ることがある
// （metadataUsageの`about`節と同型のカンマ区切りリスト化。2026-08-31、
// add_commentstmt_multitarget_about対応中に発見）。
commentStmt
    : 'comment' simpleName? ('about' about+=namespacePath (',' about+=namespacePath)*)? ('locale' locale=STRING_LITERAL)? DOC_COMMENT
    ;

// `doc locale "en_US" /* ... */`（CommentTest.sysml）のように、ロケール
// 注釈`locale`節を持つことがある（2026-08-28、参照実装比較レポートP1-5で
// 発見）。
documentationStmt
    // `doc <B> /* */`（短い名前の付いた文書。KerML の ShortName_Scoping_Valid2 で実測）
    // `private doc ontologyDefinition /* ... */`（可視性の付いた文書）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    : visibilityIndicator? 'doc' ('<' docShortName=(ID | QUOTED_NAME) '>')? simpleName? ('locale' locale=STRING_LITERAL)? DOC_COMMENT
    ;

textualRepresentationStmt
    // `language`に専用ラベルを使う（無ラベルの`STRING_LITERAL`のままだと、
    // 新設した`locale=STRING_LITERAL`と合わせて`ctx.STRING_LITERAL()`が
    // リストを返すようになり、既存の`ctx.STRING_LITERAL().getText()`呼び
    // 出しと衝突するため。requirementUsageのshortName追加時と同じ問題）。
    // `rep language "C" /* ... */`（dfa-coverage-advanced.sysml）のように、
    // `rep`キーワード単体で名前を省略し、直後に`language`を続ける形も
    // ある（従来`('rep' simpleName)?`が1つの塊として任意化されており、
    // `rep`を使うなら名前も必須と誤って要求していた。2026-08-31、
    // fix_textualrepresentationstmt_bare_rep_keyword対応中に発見）。
    : 'rep'? simpleName? 'language' language=STRING_LITERAL ('locale' locale=STRING_LITERAL)? DOC_COMMENT
    ;

// 公式コーパスは`doc`/`comment`キーワードを一切伴わない裸の`/* ... */`
// ブロックコメント（DOC_COMMENT）を、通常のコード中コメントと同じ感覚で
// 常用する（例: `/* Quantity definitions referenced from other ISQ
// packages */`がパッケージ本体直下に単独で置かれる）。`DOC_COMMENT`は
// SKIP/HIDDENチャンネルに置かれておらず`doc`/`comment`/`rep`経由でのみ
// 消費されるため、このキーワード無し形をpartBodyElement/packageBodyElement
// の代替として明示的に扱う必要がある。documentationStmtの名前無し形
// （`doc /* ... */`）と同じAST形状（type:"documentation",
// identification:None）で出力する。
// `locale "en_US" /* ... */`（`doc`/`comment`キーワード無し、CommentTest.sysml
// 冒頭）のように、裸の`/* ... */`もlocale節を持てる（2026-08-28、参照実装
// 比較レポートP1-5で発見）。
bareDocComment
    : ('locale' locale=STRING_LITERAL)? DOC_COMMENT
    ;

// KerMLの`alias`文（別名宣言）。公式コーパスでは`alias Box for
// RectangularCuboid;`のように単純だが、名前・対象どちらも記号を含む名前
// （`'3dVectorQuantityValue'`、`'m/s²'`、`'*'`等）をQUOTED_NAME形式で書く
// ケースが多い（`simpleName`はID/QUOTED_NAME両方を包含済みのためそのまま
// 再利用できる）。対象は`alias Torque for ISQ::TorqueValue;`
// （Documentation Example.sysml）のように`::`修飾されることがあるため
// namespacePathを使う（2026-08-28、参照実装比較レポートP0-1で発見）。
// `alias`は`;`終端だけでなく、`alias AttributeValue for DataValue
// { doc /* ... */ }`のようにbodyを持てる形も公式コーパスに存在する
// （`Attributes.sysml`）。
// `public alias X for Y;`（Package Example.sysml）のように、
// visibilityIndicatorが付くことがある（`alias`自体が固有のキーワード
// のため、他規則との曖昧性は生じない。2026-08-29、235件パース失敗の
// 要因分析で発見）。
aliasStmt
    : visibilityIndicator? 'alias' simpleName 'for' target=namespacePath ( partBody | ';' )
    ;

// --- case / analysis case / verification case / use case (8.2.2.22-25) --------
// "analysis case def" ではなく "analysis def"、"verification case def"
// ではなく "verification def" である点に注意。
// `_check_case_def`等（linter.py:1923-2011）はいずれも `name` しか読まないため
// （_usageは無ければWARNING、_defは無ければERROR）、全て同じ簡略形で実装する。
// 型付け（`: Type`）は無し（constraint_usage_declaration相当の一般形は
// 未対応）。
// この17構文は全て`inheritanceClause?`を持つ（_def/_usage問わず。共有
// ヘルパー`_named_simple_node`側で一括対応する）。
caseDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'case' 'def' simpleName? inheritanceClause? ( caseBody | ';' )
    ;

// 引数と、`snapshot action z { ... }` などの本体。書ける文は宣言の種類（action・state・…）で変わるので、
// ここではすべてを受け付け、member_rules が確かめる（2026-12-27）
memberBody
    : '{' memberBodyElement* resultExpressionMember? '}'
    ;

memberBodyElement
    : partBodyElement
    | flowControlNode
    | terminateActionStmt
    | assignmentStmt
    | sendActionStmt
    | acceptActionStmt
    | entryActionMember
    | doActionMember
    | exitActionMember
    | transitionStmt
    | guardedTargetSuccessionStmt
    | defaultTargetSuccessionStmt
    ;

caseBody
    : '{' caseBodyElement* resultExpressionMember? '}'
    ;

// case の本体。参照実装（CaseBody）と同じく、アクションの本体の文も書ける（2026-12-27）。
caseBodyElement
    : partBodyElement
    | flowControlNode
    | terminateActionStmt
    | assignmentStmt
    | sendActionStmt
    | acceptActionStmt
    | guardedTargetSuccessionStmt
    | defaultTargetSuccessionStmt
    ;

// `ref analysis self : AnalysisCase :>> Case::self;`（AnalysisCases.sysml）
// のように、この4つの裸usage規則（case/analysis/verification/use case）は、
// attributeUsage/partUsage/portUsage/featureUsageと同じredefinition機能
// 一式（visibility・ref・名前省略・型節+多重度・pre/post redefine節）を
// 持つ（`inheritanceClause?`ではなくpartUsageと同型の規則を使う）。`_def`側は
// `inheritanceClause?`のままでよい。
// `variation case ...`（VariabilityTest.sysml xpect版）のように、
// Variability機能の先頭修飾子がここにも付く（2026-08-28、730件パース
// 失敗の要因分析で発見）。
// `case c1: C1, C2;`（CaseUsage_Invalid.sysml）のように、型節がカンマ区切り
// の複数型を取ることがある（calculationUsageと同じ理由。2026-08-28、
// 730件パース失敗の要因分析で発見）。
caseUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'case' simpleName?
      caseTail
      ( caseBody | ';' )
    ;

// `individual analysis def FuelEconomyAnalysis_1 :> FuelEconomyAnalysis;`
// （AnalysisIndividualExample.sysml）のように、`individual`先頭修飾子も
// 持ちうる（occurrenceDef/partDef等と同じ設計。2026-08-29、730件
// ベースライン154件エラー要因分析で発見）。
// `analysis def MassAnalysisCase { ... vehicle.mass }`（10a-Analysis.sysml、
// AnalysisTest.sysml）のように、本体末尾に`;`無しの裸の戻り値式
// （resultExpressionMember、calculationDef/constraintDefと同型）を
// 持ちうる。calcBodyElementはpartBodyElementを含む上位互換のため、
// bodyの要素種別をcalcBodyElementへ差し替える（2026-08-29、730件
// ベースライン154件エラー要因分析で発見）。
analysisCaseDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'analysis' 'def' simpleName? inheritanceClause? ( calcBody | ';' )
    ;

// `variation analysis a1;`（VariabilityTest.sysml）のように、Variability
// 機能の先頭修飾子がここにも付く（2026-08-28、730件パース失敗の要因分析
// で発見）。
// `analysis ac2: AC1, AC2;`（CaseUsage_Invalid.sysml）のように、型節が
// カンマ区切りの複数型を取ることがある（caseUsageと同じ理由。2026-08-29、
// add_bare_include_shorthand対応中に連鎖的に発見）。
// `individual analysis fuelEconomyAnalysis_1 : FuelEconomyAnalysis_1 { ... }`
// （AnalysisIndividualExample.sysml）のように、`individual`先頭修飾子も
// 持ちうる（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
// `analysis analysisCase : AnalysisCase { ... vehicle.mass }`のように、
// analysisCaseDefと同じく本体末尾に裸の戻り値式（resultExpressionMember）
// を持ちうるため、bodyの要素種別をcalcBodyElementへ差し替える
// （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
analysisCaseUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'analysis' simpleName?
      caseTail
      ( calcBody | ';' )
    ;

// `verification def VerificationCase { ... VerificationCases::PassIf(v.m
// == 0) }`（VerificationTest.sysml）のように、analysisCaseDefと同じく
// 本体末尾に裸の戻り値式（resultExpressionMember）を持ちうるため、
// bodyの要素種別をcalcBodyElementへ差し替える（2026-08-29、730件
// ベースライン154件エラー要因分析で発見）。
verificationCaseDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'verification' 'def' simpleName? inheritanceClause? ( calcBody | ';' )
    ;

// `variation verification v1;`（VariabilityTest.sysml）のように、
// Variability機能の先頭修飾子がここにも付く（2026-08-28、730件パース
// 失敗の要因分析で発見）。
verificationCaseUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'verification' simpleName?
      caseTail
      ( calcBody | ';' )
    ;

useCaseDef
    // `use case transportPassenger:TransportPassenger{ first start; then fork fork1;
    //     join join1; then action trigger accept ignitionCmd:IgnitionCmd; ... }`
    // （SysML v2 Spec Annex A SimpleVehicleModel.sysml:1384-1440）のように、
    // use case の本体は制御フロー（fork/join・then action ... accept 等）を
    // 持てる。SysML v2 の UseCaseUsage は CaseUsage → CalculationUsage →
    // ActionUsage の特化であり振る舞いなので、本体は partBodyElement ではなく
    // actionBodyElement が正しい（actionBodyElement は最終代替として
    // partBodyElement を含む上位集合なので、従来受理していた形はすべて通る）。
    // 2026-09-04、比較レポートv2 §v2-6。当初 G5(`action trigger accept`) と
    // G7(fork/join) を別原因と数えたが、どちらも action def 本体では単独で
    // パースできており、実際には「use case 本体が制御フローを受け付けない」
    // という単一の原因だった。
    // `#systemUseCase use case def DeliverPackage { ... }`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'use' 'case' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')?
      simpleName? inheritanceClause? ( useCaseBody | ';' )
    ;

// `variation use case uc1 { variant use case uc11; variant use case
// uc12; }`（VariabilityTest.sysml）のように、Variability機能の先頭修飾子
// がここにも付く（2026-08-28、730件パース失敗の要因分析で発見）。
// `use case 'provide transportation' : 'Provide Transportation' { ... }`
// （Use Case Usage Example.sysml）のように、型節がQUOTED_NAME（スペースを
// 含む名前の引用形）を取ることがある（従来はIDのみだった。`typeRef`と
// いう専用ラベルを使うことで、`_usage_keyword_node`の既存のToken対応
// パスがそのまま使える。2026-08-28、730件パース失敗の要因分析で発見）。
// `then use case 'drive vehicle' { ... }`（Use Case Usage Example.sysml）
// のように、`then`前置を持ちうる（includeUseCaseUsage等の多くの規則
// では既に`isThen`対応済みで非対称だった。2026-08-29、235件パース失敗
// の要因分析で発見）。
// `use case uc2: UC1, UC2;`（CaseUsage_Invalid.sysml）のように、型節が
// カンマ区切りの複数型を取ることがある（caseUsage/analysisCaseUsageと
// 同じ理由。2026-08-29、add_analysiscaseusage_multitype対応中に連鎖的に
// 発見。同一ファイルの並列テストケースで発覚）。
useCaseUsage
    // `use case :>> deliverPackage : UseCases::DeliverPackage { ... }`（修飾名の型）・
    // `use case useCases [0..*] : SystemUseCase { ... }`（名前の後の多重度）（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'use' 'case' simpleName?
      caseTail
      ( useCaseBody | ';' )
    ;

// `then include use case detectThreat : DetectThreat { ... }`
// （UseCasesHull.sysml）のように、他の多くの規則（performActionStmt等）
// と同様に`then`前置を持ちうる。`include use case uc1 : UC1;`（型節）・
// `include use case uc2 { ... }`（body）・`include use case enterHome_a
// :> enterHome [1..5];`（redefine節+多重度、useCaseUsageと同型の順序）
// もあるため、useCaseUsageと同じredefinition機能一式を持たせる
// （2026-08-29、235件パース失敗の要因分析で発見）。
includeUseCaseUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'include' 'use' 'case' simpleName?
      caseTail
      ( useCaseBody | ';' )
    ;

// `include uc2;`・`include system.uc1;`（UseCaseTest.sysml）・
// `include 'add fuel'[0..*] { ... }`（Use Case Usage Example.sysml）の
// ように、`use case`キーワードを完全に省略した裸の`include`短縮形も
// ある（includeUseCaseUsageとは別の、より簡略な代替形。2026-08-29、
// 235件パース失敗の要因分析で発見）。
// `then include 'enter vehicle' { ... }`（18-Use Case.sysml）のように、
// includeUseCaseUsageと同様`then`前置も持ちうる（2026-08-29、235件パース
// 失敗の要因分析で発見）。
bareIncludeStmt
    : isThen='then'? variability='variant'? 'include' ref=namespacePath featureTail ( caseBody | ';' )
    ;

// --- view / viewpoint / rendering (8.2.2.26) -----------------------------------
// `view def <gv> GeneralView { ... }`のように、view defもShortName注釈を
// 取りうる（公式コーパスで8件、`StandardViewDefinitions.sysml`）。
viewDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'view' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `ref view :>> self : View;`・`abstract ref view subviews : View[0..*] :>
// views { ... }`（Views.sysml）のように、他のusageキーワード規則と同じ
// redefinition機能一式（visibility・ref・名前省略・型節+多重度・pre/post
// redefine節）を持つ。`view vw specializes V1;`のように`specializes`
// キーワードも使うため、case等の規則と同様`specializes`を含める。
// `view batmobileParts : 'Part list' { ... }`（DontPanic-SysMLv2-
// Batmobile.sysml）・`view 'vehicle structure view' : 'Part Structure
// View' { ... }`（Views Example.sysml）のように、型節が記号を含む名前を
// QUOTED_NAME形式で書いた型参照を取ることがある（他の多くの規則で
// 既に行っているID→QUOTED_NAME許容拡張と同型。2026-08-31、
// add_viewusage_quoted_type_ref対応中に発見）。
viewUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'view' simpleName?
      // `view v : StandardViewDefinitions::GeneralView`・`: DS_Views::SymbolicViews::gv`（3 つ目の held-out。
      // 修飾名の型。2026-11-05）
      caseTail
      ( partBody | ';' )
    ;

viewpointDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'viewpoint' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

viewpointUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'viewpoint' simpleName?
      caseTail
      ( partBody | ';' )
    ;

renderingDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'rendering' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `rendering :>> subrenderings[0..*] = columnView.viewRendering;`
// （Views.sysml）のように、redefine対象へ`default`ではなく`=`で直接式を
// 代入する形もある（他のusage規則(attribute/item/ref等)と同じ`=`値代入）。
renderingUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'rendering' simpleName?
      caseTail
      ( partBody | ';' )
    ;

// `render rendering r1: R[0..1];`・`render r;`・`render r [0..*];`・
// `render asElementTable { view :>> columnView[1] { render
// asTextualNotation; } }`（ViewTest.sysml、11a-View-Viewpoint.sysml、
// Views Example.sysml他）のように、`render`はview/viewpoint定義本体で
// 使用するrendering usageを選択・参照する専用文（`renderingUsage`の宣言
// キーワード`rendering`とは別物）。`rendering`キーワード付きは新規
// rendering usageのインライン宣言、省略形はライブラリ組み込み
// （asTreeDiagram等）・既存宣言済みrenderingへの単純な参照。
// 2026-08-29、730件ベースライン154件エラー要因分析で発見。
renderStmt
    // `render rendering : StringCellRendering :>> asTableCell { }`・`render rendering :>> asTable;`（名前の無い
    // rendering、修飾名の型、特化）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    : 'render' ref=namespacePath allocationTail ( partBody | ';' )
    | 'render' isRendering='rendering' simpleName? featureTail ( partBody | ';' )
    ;

// --- metadata (8.2.2.27) --------------------------------------------------------
// `_check_metadata_usage`（linter.py:2091）はnameかusage_declaration.type_spec
// のどちらかがあればよいが、ここではnameのみ実装する（typeSpecは未対応）。
// `metadata def <cause> CauseMetadata :> SemanticMetadata { ... }`のように、
// metadata defもShortName注釈を取りうる（公式コーパスで10件、最頻出）。
// `#MetaOnly metadata def MD;`（前置メタデータ注釈。参照実装は受理する、2026-10-23）
metadataDef
    : visibilityIndicator? isAbstract='abstract'? prefixMetadataAnnotation* 'metadata' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `@Classified { classificationLevel = ...; }`/`@Security;`
// （MetadataTest.sysml）のように、`metadata`キーワードを省略した
// `@Type`ショートハンド形も使われる（2026-08-28、参照実装比較レポート
// P0-4で発見）。`@`はこれまでlexerのどの規則にも登場しないトークンで、
// 遭遇すると`token recognition error`（構文エラーより重症、エラー回復
// すら効かない）になっていた。
// `#Security #Classified metadata Classified { ... }`（MetadataTest.sysml）
// のような`#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見。
// `@`ショートハンド形での実例は未確認のため据え置き）。
// `metadata InterfaceCompatibilityIssue : Issue about
// engineToTransmissionInterface { ... }`（IssueMetadataExample.sysml）・
// `metadata SafetyFeature about a, b, c;`（Metadata Example-1.sysml）の
// ように、`metadata <name> [: Type] about <ref1>[, <ref2>...]`という
// 頻出パターンに対応する（従来型節・about節のいずれも無かった。
// 2026-08-29、730件ベースライン154件エラー要因分析で発見）。
metadataUsage
    : prefixMetadataAnnotation* isAbstract='abstract'? prefixMetadataAnnotation* 'metadata' simpleName (':' typeRef=namespacePath)? inheritanceClause?
      ('about' aboutTargets+=namespacePath (',' aboutTargets+=namespacePath)*)?
      ( metadataBody | ';' )  # metadataUsageKeyword
    // `@Rationale about engineTradeOffAnalysis::vehicle_b_engine4cyl{ ... }`・
    // `@Risk about X::y::z { ... }`（SysML v2 Spec Annex A SimpleVehicleModel.sysml:
    // 1121,1128,1134）のように、`@`短縮形も`about`節を持ちうる。`metadata`
    // キーワード形（上の代替）には既にあったのに短縮形には無い、という
    // 実装の非対称性だった（2026-09-04、比較レポートv2 §v2-6 G3。参照実装は
    // 同ファイル全体に対して診断0件＝この記法を受理する）。
    // `@tag1 : TwoColumnTag { }`（名前の付いた短縮形）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | '@' (declaredName=simpleName ':')? typeRef=namespacePath
      ('about' aboutTargets+=namespacePath (',' aboutTargets+=namespacePath)*)?
      ( metadataBody | ';' )                                                                 # metadataUsageShorthand
    ;

metadataBody
    : '{' metadataBodyElement* '}'
    ;

metadataBodyElement
    : partBodyElement
    | qualifiedValueStmt
    ;

// `@M { P::M::f = 3; }`: 修飾名で書いた値（参照実装の MetadataBodyUsage。2026-12-27）
qualifiedValueStmt
    : 'ref'? target=longPath '=' value=expression ';'
    ;

longPath
    : ('$' | ID | QUOTED_NAME) ('::' (ID | QUOTED_NAME))+
    ;

// --- calculation def / constraint def (8.2.2.19, 8.2.2.20) --------------------
// キーワードは"calculation"ではなく"calc"。本体（calculation_body）は
// `';' | '{' ... '}'`。中身は他のdefと同じpartBodyElementに加えて、
// 計算/制約の結果を表す式文（resultExpression）を許可する。
// `private calc def excludingOnce { ... }`（Interfaces.sysml）・`private
// abstract constraint def RequirementConstraintCheck { ... }`
// （Requirements.sysml）のように、visibilityIndicator（private/public/
// protected）が付く形がある（公式コーパス全体で3件のみ、attributeUsage等と
// 同じ順序でabstractより前）。
calculationDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'calc' 'def' simpleName? inheritanceClause? ( calcBody | ';' )
    ;

constraintDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'constraint' 'def' simpleName? inheritanceClause? ( calcBody | ';' )
    ;

// calc・constraint・analysis・verification の本体（CalculationBody）。結果の式は最後に 1 つだけ書ける。以前は
// 途中にも書けたため、`a + b` を「`a` で終わり、次の要素が `+b`」とも読めてしまい、式のたびに両方を先まで調べて
// 遅かった。本体を書く規則が多いとその数だけ繰り返すので、1 つの規則にまとめる（2026-12-27）。
calcBody
    : '{' calcBodyElement* resultExpressionMember? '}'
    ;

calcBodyElement
    : calcParameter
    | partBodyElement
    | flowControlNode
    | terminateActionStmt
    | assignmentStmt
    | sendActionStmt
    | acceptActionStmt
    | guardedTargetSuccessionStmt
    | defaultTargetSuccessionStmt
    ;

// `seq->excludingAt(position)`（Interfaces.sysml、calc def本体の最後の
// 文）のように、`return`キーワードも終端の`;`も伴わない裸の暗黙戻り値式
// （KerMLのFunctionExpressionの末尾式相当）も受理する。終端の`;`は省略可能
// （本来は本体の最後の文のみ許容されるが、この文法は厳密なspec準拠
// バリデータではないため、そこまでの制約は設けない）。
resultExpressionMember
    : expression ';'?
    ;

// `constraint def`本体内の`in`/`out`/`inout`パラメータ宣言（例:
// `in unitPowerFactors: UnitPowerFactor[*] ordered;`、
// `MeasurementReferences.sysml`の`VerifyUnitPowerFactors`）と、名前付き
// 制約を型として参照する`assertConstraintUsage`側でのパラメータ束縛
// （例: `in unitPowerFactors = MeasurementUnit::unitPowerFactors;`）を
// 1つの規則で受理する。型節と値節はどちらも省略可能で、宣言側は型節のみ、
// 束縛側は値節のみを使う。公式コーパス全体でこのパターンは
// `MeasurementReferences.sysml`の1ファイルのみで確認されている。
// `return sampling = new SampledFunction(...);`・`return result =
// allTrue(assumptions()) implies allTrue(constraints()) { doc ... }`の
// ように、`return`キーワードを伴う値代入付きパラメータも受理する
// （`direction`は`in`/`out`/`inout`のみのため、この規則専用に`'return'`を
// 並列で追加。他の`direction`利用箇所[actionParameter]には影響しない）。
// `return`は`return : MeasurementUnit[1];`という名前省略形でも使われる
// ため、simpleNameも任意化してある。値代入後は既存のセミコロン終了に
// 加え、`{ ... }`という本体も選択できる。
// `return : Boolean[1] = NumericalFunctions::isZero(x.num);`のように、
// 型節+多重度+値代入を同時に持つ形（公式コーパス全体で`return`のみ6件・
// 2ファイル、SampledFunctions.sysml/QuantityCalculations.sysml）もある
// ため、型節・値節はそれぞれ独立に任意である。
// `in part : Engine;`・`return part : Engine;`（TradeStudyTest.sysml）
// のように、actionParameterと同型の`kind`（item/attribute/ref/part/
// calc/action）節を持つことがある（従来calcParameterにはkind節が
// 一切なく、`part`に限らず全種別が未対応だった。2026-08-29、235件
// パース失敗の要因分析で発見）。
// `in requirement fuelEconomyRequirement : FuelEconomyRequirement;`
// （Vehicle Analysis Demo.sysml、10c-Fuel Economy Analysis.sysml）の
// ように、`requirement`種別も抜けていた（2026-08-29、730件ベースライン
// 154件エラー要因分析で発見）。
calcParameter
    : (direction | dirReturn='return')
      kind=('item' | 'attribute' | 'ref' | 'part' | 'calc' | 'action' | 'requirement')?
      simpleName?
      (':' namespacePath multiplicitySpec?)?
      ('=' expression)?
      ( calcBody | ';' )
    ;

// --- assert constraint usage (8.2.2.20) ----------------------------------------
// bare形（`assert constraint c;`）は
// {"type":"constraint_stmt","children":[{"type":"assert_constraint_usage",
// "is_negated":bool,"name":str,"type_name":"","result_expression":None,
// "children":[]}]}という入れ子で返す（owned_reference_subsetting経由の
// 代替形は未対応）。
// 公式コーパスでは名前が省略される形（`assert constraint { expr }`）と、
// bodyが単一の真偽式のみで末尾の`;`を伴わない形（`assert constraint
// boundMatch { (isBound == mRef.isBound) or (not isBound and
// mRef.isBound) }`）が多用されている（9ファイル）ため、simpleNameを
// 任意化し、単一式のみのbody（`resultExpr=expression`）を既存の
// calcBodyElement*形と並列の代替として持つ。
// `assert constraint 名前 : 型参照 { in param = value; ... }`という、
// 名前付きconstraint defを型として参照しつつパラメータを束縛する形
// （`MeasurementReferences.sysml`）にも対応する。型参照節
// `(':' typeRef=namespacePath)?`を持ち、body側は既存の
// `calcBodyElement*`（`calcParameter`経由で`in param = value;`を受理）を
// そのまま再利用する。
// `require constraint { eval(selectedAlternative) == best }`
// （TradeStudies.sysml）のように、`assert`と全く同じ位置・形状で
// `require`キーワードも使われる（KerMLの要求済み制約：`assert`は
// 「表明」、`require`は「要求」という意味の違いだが構文は同一）。
// `assertKind`ラベル付きトークンとして並列に持つ。
// `private assert constraint originalNotDerived { ... }`
// （DerivationConnections.sysml/CausationConnections.sysml、3件すべて
// `private`）のように、`visibilityIndicator`を持つ（calculationDef/
// constraintDefと同じ設計、キーワードの前に`visibilityIndicator?`）。
// `private assert constraint originalNotDerived { doc /* ... */
// derivedRequirements->excludes(originalRequirement) }`のように、単一の
// 真偽式のみのbody（`resultExpr`）の前に`doc`コメントが先行することが
// ある（3件すべてで確認）ため、`documentationStmt*`を`resultExpr`の前に
// 持つ。
// `assume constraint fuelConstraint { ... }`（8-Requirements.sysml）のように、
// `assert`/`require`と同じ位置・形状で`assume`キーワードも使われる
// （KerMLの要求済み制約：`assume`は「前提」の意味）。`require constraint
// c1 :>> c;`（RequirementTest.sysml）のようにredefine節（複数可）も
// 取りうる。`#goal requirement { assume #goal constraint ...; }`
// （RequirementMetadataExample.sysml）のような`#Type`プレフィックス注釈
// も持つ（2026-08-28、730件回帰チェックで発見。以前は`assume`キーワード
// 自体・redefine節・prefixMetadataAnnotationのいずれも未対応だった）。
// `assert constraint two_types : AConstraint, ABlock;`
// （ConstraintUsage_Invalid.sysml）のように、型節がカンマ区切りの複数型を
// 取ることがある（constraintUsageと同じ理由。2026-08-28、730件パース
// 失敗の要因分析で発見）。
assertConstraintUsage
    // `assert constraint c : T [*] :> d { }`・`assert constraint :>> d [*] { }`（多重度）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* assertKind=('assert' | 'require' | 'assume') prefixMetadataAnnotation* ('not')? 'constraint' simpleName?
      featureTail
      ( '{' documentationStmt* resultExpr=expression '}' | calcBody | ';' )
    // `assert mc { in totalMass = m; ... }`・`assert not massLimitation
    // { :>> mass = vehicle3.mass; ... }`（MassConstraintExample.sysml、
    // ConstraintTest.sysml）のように、継承した制約フィーチャーを暗黙に
    // 再定義する場合、`assert`単体では`constraint`キーワード自体を省略
    // した`assert <name> { パラメータ束縛 }`形が広く使われる。`require`/
    // `assume`は同型の`constraint`省略形が別途`requireUsage`として既に
    // 存在するため、ここでは`assert`のみに限定する（`requireUsage`との
    // 曖昧な衝突を避けるため。2026-08-29、730件ベースライン154件エラー
    // 要因分析で発見）。
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* assertKind='assert' prefixMetadataAnnotation* ('not')? ref=namespacePath
      featureTail
      ( '{' documentationStmt* resultExpr=expression '}' | calcBody | ';' )
    ;

// --- calculation usage / constraint usage (8.2.2.19, 8.2.2.20) -----------------
// `_check_calculation_usage`/`_check_constraint_usage`（linter.py:808,851）
// は`type_name`のみ読む。
// `ref calc self: Calculation :>> Action::self, Evaluation::self;`
// （Calculations.sysml）・`calc :>> getNextState: GetNextState { ... }`
// （StateSpaceRepresentation.sysml、名前省略形）のように、partUsage等と
// 同型のredefinition機能一式（visibility・ref・名前省略・pre/post
// redefine節）を持つ。
// `calc <ln> naturalLogarithm { ... }`（CoSMAQuantitiesAndUnitsPackage.sysml）
// のようなShortName注釈（P1-1でpartUsage/requirementUsage等には追加済み
// だったが、calculationUsageへの追加を見落としていた。2026-08-28、
// 730件回帰チェックで発見）。`typeRef`という専用ラベルを使う（無ラベルの
// `ID`のままだとshortNameのID代替と合わせて`ctx.ID()`がリストを返す
// ようになり、`_usage_keyword_node`の単純な`ctx.ID()`呼び出しと衝突する
// ため。requirementUsage対応時と同じ理由）。
// `calc f1 : F1, F2;`（CalculationUsage_Invalid1.sysml、参照実装は構文上は
// 受理しつつ「1つの型のみ許可」という別の意味検証エラーを出す）のように、
// 型節がカンマ区切りの複数型を取ることがある（他の多くのusage系規則にも
// 共通する一般的なKerMLのFeatureTyping機構。2026-08-28、730件パース失敗の
// 要因分析で発見）。
calculationUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'calc' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName?
      // `calc 'Solve for Pressure1' : 'Ideal Gas Law';`（Turbojet Stage
      // Analysis.sysml）のように、型節がQUOTED_NAME型参照を取ることも
      // ある（従来`ID`決め打ちだった。2026-08-29、
      // add_calculationusage_quoted_type_ref対応中に発見）。
      // `calc f4: A::f1;`（CalculationUsage_Invalid1.sysml）のように、
      // '::'区切りの型参照も取りうる（従来ID/QUOTED_NAME単一セグメント
      // のみだった。requirementUsageと同じnamespacePathに拡張。2026-09、
      // 参照実装比較レポートで発見）。
      featureTail
      ( calcBody | ';' )
    ;

// `constraint { stateSpace.order == order }`（StateSpaceRepresentation.
// sysml）のように、名前もキーワード修飾子も伴わない裸のconstraint usage
// が、括弧内に単一の真偽式のみを持つ形（セミコロン無し）を取ることが
// ある。`assertConstraintUsage`が持つ`resultExpr=expression`代替と同型の
// 代替を持つ。
// `assert constraint two_types : AConstraint, ABlock;`
// （ConstraintUsage_Invalid.sysml）のように、型節がカンマ区切りの複数型を
// 取ることがある（calculationUsageと同じ理由。2026-08-28、730件パース
// 失敗の要因分析で発見）。
// `#g constraint c1;`（前置メタデータ注釈。参照実装は受理する、2026-10-23）
constraintUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'constraint' simpleName?
      featureTail
      ( '{' resultExpr=expression '}' | calcBody | ';' )
    ;

// --- satisfy requirement usage (8.2.2.21.2) -------------------------------------
// 参照: SysML.xtext の `satisfy_requirement_usage_stmt`。キーワードは
// "satisfiedBy"（camelCase）。
// bare参照形（`assert satisfiedBy x;`、type_name無し）と名前付き型付き形
// （`assert satisfiedBy requirement x : R;`）の両方を実装する。
// `_check_satisfy_requirement_usage`（linter.py:883）は `type_name` のみ読む
// （無ければチェックをスキップするだけで、エラーにはならない）。
// `satisfy requirement viewpointConformance by that { doc ... require
// viewpointSatisfactions { ... } }`（Views.sysml）のように、`satisfy
// requirement <名前> by <参照> { ... }`というbodyありの形も、既存の
// セミコロン終端形（`assert ... satisfiedBy ...;`）とは別の代替として持つ。
// `satisfy 'flr-R001' by performLunarMission.outbound.prep.load;`
// （FunctionSpecificationPackage.sysml）のように、既存のrequirement usageを
// 名前だけで参照する場合、`requirement`キーワードを省略できる
// （2026-08-28、730件パース失敗の要因分析で発見）。
// `satisfy Drone_StakeholderRequirements::longDistance by drone;`
// （Drone_BaseArchitecture.sysml）のように、`satisfy`対象の参照名も`::`
// 修飾を取りうる（simpleNameではなくnamespacePathを使う。2026-08-28、
// 730件パース失敗の要因分析で発見）。
// `satisfy r by p;`・`assert satisfy r by q;`・`not satisfy r1 by p;`・
// `assert not satisfy r1 by q;`（RequirementTest.sysml）のように、
// `satisfy...by`形自体にも`assert`/`not`前置修飾子が（互いに独立して）
// 付きうる（従来この代替は前置修飾子を一切持たず、`assert`/`not`は
// `satisfiedBy`キーワード形にしか無かった。2026-08-29、730件ベースライン
// 154件エラー要因分析で発見）。
// `satisfy requirement req1 : Req1 by system;`
// （RequirementDerivationExample.sysml）のように、nameRefと`by`の間に
// 型節`: Type`を挟むことがある。`satisfy 'system structure
// perspective';`（11a-View-Viewpoint.sysml）のように、`by`節自体を
// 省略した裸参照形（既存のrequirement usageを名前のみで参照する形）も
// ある（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
satisfyRequirementUsage
    : 'assert' ('not')? 'satisfiedBy' ( 'requirement' simpleName ':' ID | simpleName ) ';'
    // `satisfy requirement : R by x;`（名前の無い requirement usage の宣言。advent-of-sysml-v2 lesson24）。
    // 後半はほかの宣言と同じ（`satisfy requirement c :> g = v by x;`。2026-12-27）
    | variability='variant'? ('assert')? ('not')? 'satisfy' (isRequirement='requirement' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? | nameRef=namespacePath)
      featureTail ('by' by=namespacePath)? ( partBody | ';' )
    ;

// `verify requirement : R;`・`verify requirement massRequirement :
// MassRequirement;`（VerificationTest.sysml、9-Verification-simplified.sysml）
// のように、`verify`は`requirement`キーワード付きで無名/有名の
// インラインrequirement usage宣言（型節付き）を導入できる。一方
// `verify r;`・`verify vehicleSpec by VehicleTest;`・`verify
// vehicleMassRequirement :>> massRequirement;`（diagnostics.test.ts、
// 9-Verification-simplified.sysml）のように、既存requirement usageへの
// 裸参照（`by`節・redefine節・body節はいずれも任意）という形も別途ある。
// `requirement`キーワードの有無で2つの代替を判別する（2026-08-28、730件
// パース失敗の要因分析で発見）。
verifyRequirementUsage
    : 'verify' 'requirement' simpleName?
      featureTail
      ( partBody | ';' )
    // `verify massCheck : MassLimitRequirement;`（`requirement` 無しで型を書く LLM の誤り）。
    // 参照実装はこれを受け付け、massCheck を参照として解決する
    // （Couldn't resolve reference to Feature 'massCheck'.、2026-10-16 llm-sonnet-B1）
    | 'verify' nameRef=namespacePath
      allocationTail ('by' by=namespacePath)?   // `by` は参照実装では構文エラー（member_rules が指摘する）
      ( partBody | ';' )
    ;

// `require viewpointSatisfactions { ref :>> ownedPerformances::this,
// subperformances::this default that.that; }`（Views.sysml、
// `satisfyRequirementUsage`のbody内にネスト）のように、`require`単体
// （`constraint`キーワード無し）で名前+bodyを導入する形が別途存在する
// （`require constraint { expr }`とは`constraint`キーワードの有無で異なる
// 別形）。`assume c1 [0..*];`（RequirementTest.sysml）のように`assume`
// キーワードも同じ位置で使われ、多重度（`[...]`）も取りうる（2026-08-28、
// 730件回帰チェックで発見）。
// `require vehicleSpecification.vehicleFuelEconomyRequirements;`
// （VehicleModel_2_Simplified.sysml）・`require vehicleSpecification::
// vehicleFuelEconomyRequirements;`（VehicleModel.sysml）のように、対象名
// が単一識別子ではなく`.`/`::`区切りのfeature chainを取ることがある
// （従来`simpleName`決め打ちだった。2026-08-29、
// add_requireusage_feature_chain_target対応中に発見）。
requireUsage
    : kind=('require' | 'assume') prefixMetadataAnnotation* target=namespacePath allocationTail ( calcBody | ';' )
    ;

// --- interface usage (8.2.2.14) -----------------------------------------------
// `_check_interface_usage`（linter.py:662）が読む `type_name`/
// `interface_part.{type,from_end,to_end}.reference_subsetting.
// referenced_feature` に合わせて実装する。
// `interface engineToTransmissionInterface: EngineToTransmissionInterface
// connect engine::drivePwrPort to transmission::clutchPort { ... }`
// （VehicleModel.sysml）のように、endが`::`修飾参照を取ることがあり
// （共有`connectorEnd`はqualifiedNameのみのため受理できない。
// investigate_connectorend_coloncolonで実際に必要と確認）、かつbody
// （`{ ... }`）を持つこともある（以前は`;`終端のみだった）。他の共有
// 参照元（allocationUsage/successionStmt/successionUsage/
// connectionUsage）は`::`が必要な公式サンプルが見つからなかったため、
// 共有connectorEnd自体は変更せず、connectUsage/bindingConnectorと同じ
// パターンでこの規則専用にconnectorEndPathへ切り替える
// （2026-08-28、investigate_connectorend_coloncolonで発見）。
// `interface APIS_transfer_interface : Interfaces::APIS_transfer_interface_def
// connect ...;`（AHFSequences.sysml）のように、名前付き代替（第1代替）の
// 型節が`::`修飾名を取ることがある（従来は単一segmentのIDのみだった。
// 2026-08-29、235件パース失敗の要因分析で発見）。`typeRef`という専用
// ラベルを使うことで、第2代替（無ラベル`ID`のみ）との判別が
// `ctx.typeRef`の有無で明確にできる。
// `interface APIS_transfer_interface : Interfaces::Interface connect
// (tlu ::> ..., apsph ::> ..., apspm ::> ...);`（AHFSequences.sysml）の
// ように、`connect`節は2項の`A to B`形だけでなく、括弧で囲んだ3項以上の
// end列（n元connect、connectUsage/connectionUsageで既に対応済みの
// `naryEnds`と同じ設計）も取りうる（2026-08-29、
// add_interfaceusage_named_type_namespacepath対応中に連鎖的に発見）。
// `interface original: FuelInterface, FuelInterface2 connect
// tankAssy.fuelTankPort to eng.engineFuelPort;`（InterfaceUsage_Invalid.sysml）
// のように、第1代替の型節がカンマ区切りの複数型を取ることがある（従来
// 単一型のみだった。2026-09、参照実装比較レポートで発見）。
interfaceUsage
    // `interface <asis> actorSystemInterfaces[1..*] : ActorSystemInterface connect ...`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'interface' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName namedMult=multiplicitySpec?
      ':' typeRef=namespacePath (',' extraTypeRefs+=namespacePath)*
      // `interface wheelToleftHalAxleInterface:WheelHubInterface
      //     connect [1] rearWheel1.lugNutCompositePort to [1] rearAxle.leftHalfAxle.shankCompositePort;`
      // （SysML v2 Spec Annex A SimpleVehicleModel.sysml:640,642,953,968,970,999）
      // のように、interface usage の connect 節も端点ごとに多重度を取りうる。
      // connectUsage（2119行付近）には既にあったのに interfaceUsage には無い、
      // という実装の非対称性だった（2026-09-04、比較レポートv2 §v2-6 G1。
      // 参照実装は同ファイル全体に対して診断0件＝この記法を受理する）。
      // 多重度は必ずラベル経由で読むこと: 無ラベルの `ctx.multiplicitySpec()`
      // は規則内の参照が複数になると戻り値が単体からリストへ変わるため、
      // 第2代替の usage 自身の多重度も `usageMult` としてラベル付けしてある。
      ( 'connect'
        ( fromMult=multiplicitySpec? connectorEndPath 'to' toMult=multiplicitySpec? connectorEndPath
        | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
        )
      )?
      ( partBody | ';' )
    // `abstract interface interfaces: Interface[0..*] nonunique :>
    // connections { doc ... }`（Interfaces.sysml）のように、`connect`を
    // 伴わない裸のinterface usage形（connection/allocation/message/flow等と
    // 同型）も第2代替として持つ（connectionUsage/flowUsageのbare形と
    // 同じ設計）。`interface : StagingInterface connect a.p to b.q;`
    // （TechnicalComponentsPackage.sysml）のように、名前を省略した
    // 型付きinterface usageへの`connect`節も第1代替では受理できない
    // （simpleNameが必須のため）ので、この第2代替にも`connect`節を追加する
    // （2026-08-28、730件パース失敗の要因分析で発見）。
    // `interface producer_2.publicationPort to server_2.publicationPort;`
    // （ServerSequenceOutsideRealization-2.sysml）のように、名前・型節・
    // `connect`キーワードすべてを省略した最小形（ドット区切りパス同士を
    // 直接`to`で接続）もある。`connect`キーワード自体を任意化することで
    // 対応する（2026-08-29、235件パース失敗の要因分析で発見）。
    // `abstract interface i = i1;`（InterfaceTest.sysml）のように、
    // `connect`節を伴わず既存のinterface usageへ`= value`で直接値代入
    // することがある（2026-08-29、730件ベースライン154件エラー要因分析
    // で発見）。
    // `interface wheelFastenerInterface1 :> wheelFastenerInterface
    //     connect [5] lugNutPort ::> lugNutCompositePort.lugNutPort to [5] shankPort ::> ...;`
    // （Annex A SimpleVehicleModel.sysml:969-970）のように、`:`型節ではなく
    // `:>`継承節を伴う形（この第2代替）でも connect 節に端点多重度が付く。
    // usage自身の多重度は`usageMult`ラベル経由で読むこと（無ラベルの
    // `ctx.multiplicitySpec()`は参照が複数になるとリストを返すようになる）。
    // `interface :Interfaces::PositionInterface connect a.p to b.q;`（名前の無い形の修飾名の型）（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'interface' simpleName?
      featureTail
      ( 'connect'? bareFromMult=multiplicitySpec? connectorEndPath 'to' bareToMult=multiplicitySpec? connectorEndPath
      | 'connect'? '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'  // `interface (a, b);`
      )?
      ( partBody | ';' )
    ;

// --- allocation usage (8.2.2.15) ------------------------------------------------
// 名前付き形（`allocation x : A allocate a to b;`）と bare 形
// （`allocate a to b;`）の両方を実装する。`_check_allocation_usage`
// （linter.py:728）が読む`type_name`/`connector_part.{...}`に合わせる。
// `abstract allocation allocations: Allocation[0..*] nonunique :>
// binaryConnections { ... }`（Allocations.sysml）のように、`allocate`
// 節を伴わない裸の`allocation`usage形（multiplicity・redefine節・body
// を伴う、itemUsage/partUsage等と同型）も持つ。
// `allocate DSLA::DroneSystem::navigationModule to Drone::controlUnit;`
// （The-SysMLv2-Book-DroneSystemModel-Example.sysml）のように、endが
// `::`修飾参照を取ることがある（共有`connectorEnd`はqualifiedNameのみの
// ため受理できない。investigate_connectorend_coloncolonで実際に必要と
// 確認）。connectUsage/interfaceUsageと同じパターンでこの規則専用に
// connectorEndPathへ切り替える（2026-08-28、発見）。
// `allocation allocation2 : Logical_to_Physical allocate ( logical ::>
// l, physical ::> p );`（AllocationTest.sysml）のように、`allocate`節は
// 2項の`A to B`形だけでなく、括弧で囲んだ3項以上のend列（connectUsage/
// connectionUsage/interfaceUsageと同じ`naryEnds`設計）も取りうる
// （2026-08-29、add_interfaceusage_nary_connect_form対応中に連鎖的に
// 発見）。
// `allocation :P allocate b to c;`（AllocationUsage_Invalid.sysml）の
// ように、名前を省略して型節から直接始める無名allocation usageも
// ある（他の多くのUsage規則と同様simpleNameを省略可能にする。2026-09、
// 参照実装比較レポートで発見）。
allocationUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'allocation' simpleName?
      allocationTail
      ( 'allocate'
        ( connectorEndPath 'to' connectorEndPath
        | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
        )
      )?
      ( partBody | ';' )
    // `allocate torqueGenerator to powerTrain { allocate
    // torqueGenerator.generateTorque to powerTrain.engine.generateTorque; }`
    // （Allocation Usage Example.sysml、12b-Allocation.sysml）のように、
    // 裸形（第2alt）にもbody（ネストした裸allocate文を含む）を持ちうる
    // （従来`;`終端のみだった。2026-08-29、730件ベースライン154件エラー
    // 要因分析で発見）。
    | variability='variant'? 'allocate'
      ( connectorEndPath 'to' connectorEndPath
      | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
      )
      ( partBody | ';' )
    ;

// 本体は他の全ての_def（part_def, item_def, port_def, interface_def等）と
// 同じフラットなchildrenリストで表す（特殊な入れ子構造は使わない）。
// `_check_connection_def`（linter.py:528）は`from`/`to`フィールドを読むが、
// body形式ではどちらも設定されない。
// `#multicausation connection def MultiCauseEffect { ... }`
// （CauseAndEffectExample.sysml）のような`#Type`プレフィックス注釈
// （2026-08-28、730件回帰チェックで発見）。
connectionDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'connection' 'def' simpleName? inheritanceClause? ( '{' connectionBodyElement* '}' | ';' )
    ;

connectionBodyElement
    : partBodyElement
    | connectionEndMember
    ;

// connection_defの他の要素同様、フラットなchildrenリストで表す（特殊な
// 入れ子構造は使わない）。`_check_connection_def`（linter.py:528）はend
// memberの型を直接検証しないため（name/from/to/connectorのみ）、意味検証上
// の価値は主に構文的完全性。
// `end occurrence source: Occurrence :>> Message::source,
// FlowTransfer::source;`（Flows.sysml、8件）・`end theCauses [*]
// occurrence theCause :> causes :>> source { ... }`
// （CausationConnections.sysml）・`end touchesToo [0..*] item
// touchedItemToo :>> ...;`（Items.sysml）・`end port source: Port :>>
// ...;`（Interfaces.sysml）・`end ref source;`（Ports.sysml）・`end
// source: Anything :>> ...;`（キーワード無し、Allocations.sysml/
// Connections.sysml）のように、`occurrence`/`port`/`item`キーワード・
// `ref`修飾子・redefine節（複数可）・body・connector end自体の別名
// （`endName [mult]`、内側featureの名前とは別）を持つ。
// `occurrence`/`port`/`item`はリテラルキーワードのため`endName`
// （`simpleName`はID/QUOTED_NAMEのみ）と衝突せず、ANTLRの通常の
// 先読みで曖昧性なく解決される。
// `end p2: ~P;`（ConjugationTest.sysml）・`end communicationPartnerB :
// ~VerbalExchange;`（family.sysml）のように、型節が`~`接頭辞（共役ポート
// 参照）を取りうる。portUsage（1990行目付近）は既に対応済みで非対称
// だった（2026-08-28、参照実装比較レポートP1-4で発見）。
// `end #cause cause1 : Causer1;`（CauseAndEffectExample.sysml）のような
// `#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
// `end #cause ::> a;`（CauseAndEffectExample.sysml）のように、名前・型節を
// 一切伴わず、`#Type`プレフィックス直後に`::>`（`references`の記号形
// 同義語）+参照先のみで構成される代替形もある（2026-08-28、発見）。
// `end :>> source ::> producer.publicationPort;`
// （ServerSequenceOutsideRealization-2.sysml）のように、名前を伴わない
// `:>>`redefine節（postKind）と直後の`::>`直接参照（directKind）を
// 同時に持つことがある（従来この2つは互いに排他的な代替として扱って
// いたため未対応だった。directKindをpostKind節の後に続く任意節として
// 統合する。2026-08-29、235件パース失敗の要因分析で発見）。
// `end [1] item a : A { ... }`（ConnectionTest.sysml）のように、
// `endName`を伴わずに多重度`[1]`だけが`'end'`直後・kindキーワードの
// 前に現れることもある（従来`endMult`は`endName`とのペアでしか現れ
// られなかった。2026-08-29、add_flow_end_member_triple_colon_gt_
// operator対応中に連鎖的に発見）。
// `end [1] part producer : PowerProducer;`（The-SysMLv2-Book-
// DroneSystemModel-Example.sysml、Connections Example.sysml）のように、
// kindキーワードは`occurrence`/`port`/`item`だけでなく`part`も取りうる
// （leading multiplicity対応と同時に発見した同一行パターン）。
connectionEndMember
    : visibilityIndicator? 'end' prefixMetadataAnnotation*
      endName=simpleName? endMult=multiplicitySpec?
      // `end #original requirement ::> credentialSecurityReq;`（3 つ目の held-out、Bruce Douglass の書籍の例。
      // requirement def の端。参照実装は構文エラーを出さない。2026-11-05）
      ( kindLead=('perform' | 'exhibit' | 'assert' | 'event')? kind=('occurrence' | 'port' | 'item' | 'part' | 'requirement' | 'action' | 'attribute' | 'concern' | 'calc' | 'verification' | 'state' | 'constraint' | 'case' | 'analysis' | 'view' | 'viewpoint' | 'rendering' | 'connection' | 'interface' | 'allocation' | 'flow' | 'message' | 'enum')
      | kindLead='include'? kindUse='use' 'case' )?
      isRef='ref'?
      innerName=simpleName?
      // 型・多重度・`crosses`・`::>`・特化は、どの順に並べてもよい（`end b : B, D ::> q crosses a.x;`・`end part a [1] : T;`。
      // 参照実装と同じ。2026-12-28 までは決まった順だけだった）。型は `::` 区切りも取り、`::> woman[1]` のように参照の
      // 直後にも多重度が付く（family.sysml L204）
      ( (':' | 'defined' 'by') conjugated='~'? typeRefs+=namespacePath (',' typeRefs+=namespacePath)*
      | tailMult+=multiplicitySpec
      | endReference
      | postKind+=(':>' | ':>>' | 'subsets' | 'redefines') postTarget+=namespacePathList
      )*
      // `end :>> source = producer.publicationPort;`（ServerSequenceRealization-2.sysml）
      ( valueOp=('=' | ':=') value=expression | 'default' ('=' | ':=')? defaultValue=expression )?
      ( partBody | ';' )
    ;

endReference
    : directKind=('::>' | 'references' | 'crosses' | '=>') directTarget=namespacePath directMult=multiplicitySpec?
    ;

// part_defと同じ簡略形のみ実装する。`allocation_usage`
// （`allocate x to y;`、connector_partを使う複雑な形）は未対応。
allocationDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'allocation' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `_check_activity_def`（linter.py:462）はaction_defと全く同じフィールド
// （name, params[].type_spec.name）を読むため、action_defと同型で実装する。
activityDef
    : isAbstract='abstract'? prefixMetadataAnnotation* 'activity' 'def' simpleName inheritanceClause? ( actionBody | ';' )
    ;

// 参照: KerML.xtext の `Type`（`TypePrefix 'type' TypeDeclaration TypeBody`）。
// type_def のみ対応する（`type T { ... }`という'def'無し形のtype_usageは
// 実サンプルで必要性が確認できていないため未対応）。`attributes` は常に
// 空リスト（body の中身は `children` に入る）。
typeDef
    : isAbstract='abstract'? prefixMetadataAnnotation* 'type' 'def' simpleName inheritanceClause? ( partBody | ';' )
    ;

// `#service def APISService { ... }`（AHFNorwayTopics.sysml）のように、
// メタデータ注釈（`#service`）付きで、種別キーワード（part/port/
// attribute等）を一切伴わない汎用def宣言もある（featureUsage（キーワード
// 無しの汎用usage形）のdef版。2026-08-29、
// add_ahfnorwaytopics_composite_gaps対応中に発見）。
featureDef
    : visibilityIndicator? prefixMetadataAnnotation* (variability='variation' | isAbstract='abstract')? prefixMetadataAnnotation* 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `specializes`/`subsets`両キーワードと複数基底（カンマ区切り、
// namespacePathListを使う）に対応し、`kind`フィールドで演算子の種類を
// 保持する（`str(inheritance)`に"subsets"という部分文字列を含ませることで、
// linter.pyの`_check_individual_specialization_consistency`
// （linter.py:2440）等のディスパッチを発火させる）。
// `subsets ... specializes ...`という両方を1文で組み合わせる形
// （`inheritance_both`）は対象外とする。
//
// 構文上は複数基底を全て受け付けるが、AST上の"base"フィールドは先頭の
// 基底のみを持つ（`_check_part_def`等の大半のlinter.pyチェック関数が
// "base"を単純な完全一致検索に使っており、カンマ区切り文字列を渡すと
// 実在する型でも「存在しない型」という誤検出になるため）。全基底は別途
// "bases"リストに保持する（antlr_transformer.pyのvisitInheritanceClause
// 参照）。
// `:>`は`subsets`の、`:>>`は`redefines`のテキスト記法における略記
// （KerML.xtext）。公式SysML v2標準ライブラリでは`attribute def`の
// ほぼ全て（800件超）が`specializes`/`subsets`キーワードではなくこの
// `:>`略記を使う。`:>>`（redefines）は公式ライブラリで未確認のため、
// 実際の使用が確認できるまで追加しない。
// 基底型は`calc def '*' specializes DataFunctions::'*' { ... }`のように
// `::`修飾名を取りうる（公式コーパスで242件・8ファイル使用）。`.`区切りの
// 実例は公式コーパス全体に無いため、`namespacePathList`（`::`区切り、
// attributeUsage等のredefine対象と同じ）を使う。
inheritanceClause
    : kind=('specializes' | 'subsets' | ':>') base=namespacePathList
    ;

// `part def <xx> Name { ... }`のように、他のdef系規則（package/view def/
// metadata def/item def/attribute usage）と同じShortName注釈を取りうる。
// `individual part def IP1 { ... }`（IndividualTest.sysml）のように、
// `individual`はpart defのプレフィックス修飾子としても使われる
// （2026-08-28、参照実装比較レポートP0-3で発見。occurrenceDef参照）。
// `#system part bm1 : Batmobile { ... }`（DontPanic-SysMLv2-Batmobile.sysml）
// のように、`#Type`プレフィックス注釈（P0-4でdependencyStmtのみ対応）は
// part def/usage等にも付きうる（2026-08-28、730件回帰チェックで発見）。
// `variation part def V :> P { variant part x : Q { ... } }`
// （VariabilityTest.sysml）のように、Variability（可変性）ライブラリ機能の
// `variation`（このdef/usage自体が可変ポイントであることを表す）/
// `variant`（variation本体内で選択肢として使われることを表す）という
// 先頭修飾子が、複数のdef/usage系規則に広く付きうる（2026-08-28、730件
// パース失敗の要因分析で発見）。isIndividualと同じ設計で先頭に追加する。
// `public abstract part def Vehicle { ... }`（comprehensive_data_loss.sysml）・
// `private part def Automobile;`（Package Example.sysml）のように、
// visibilityIndicator（public/private/protected）が付くことがある
// （calculationDef/constraintDefは既に対応済みで非対称だった。
// 2026-08-29、235件パース失敗の要因分析で発見）。
partDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'part' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( partBody | ';' )
    ;

// 参照: SysML.xtext の `ItemDefinition`（`OccurrenceDefinitionPrefix
// ItemDefKeyword Definition`）。PartDefinitionと完全に同型（bodyも同じ
// DefinitionBodyフラグメント経由）なので、partDefと同じpartBodyElementを流用する。
// `item def <xxx> Name { ... }`のように、他のdef系規則
// （package/view def/metadata def/attribute usage）と同じShortName注釈
// （KerMLの一般的な短縮名機能）を取りうる。
// `individual item def II1 { ... }`（IndividualTest.sysml）のように、
// `individual`はitem defのプレフィックス修飾子としても使われる
// （2026-08-28、参照実装比較レポートP0-3で発見。occurrenceDef参照）。
// `public item def A { ... }`（ItemTest.sysml）のように、
// visibilityIndicatorが付くことがある（partDefと同型のギャップ。
// 2026-08-29、235件パース失敗の要因分析で発見）。
// `#fmea item def 'Glucose FMEA Item' { ... }`（14c-Language
// Extensions.sysml）のように、`#Type`前置メタデータ注釈を持つことがある
// （portDef/attributeDef等と同型。2026-08-29、
// add_occurrenceusage_itemdef_prefix_metadata対応中に発見）。
itemDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'item' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( partBody | ';' )
    ;

// `ref item :>> localClock : Clock[1] default Time::universalClock { ... }`
// （SpatialItems.sysml）のように、partUsageと同型の設計（visibility・
// ref・名前省略・pre/post redefine節）に加え、attributeUsageと同じ既定値節
// （`default expression`）も許す。
// `item :>> vertices [*] = edges.vertices;`（ShapeItems.sysml/
// SpatialItems.sysml、多数件）のように、`=`値代入も持つ（既存の`default`
// 既定値節とは排他、同時使用例なし）。
// `derived ref item receiverArgument : Expression[0..1] subsets
// Metadata::metadataItems;`（SysML.sysml、177件）のように、`derived`
// 修飾キーワード（他の修飾子と同じ位置、visibilityの後・abstract/refより
// 前）も持つ。
// `individual item ii : II1;`/`individual item :>> i : II2;`
// （IndividualTest.sysml）のように、`individual`はusage側にも付く
// プレフィックス修飾子（2026-08-28、参照実装比較レポートP0-3で発見）。
// `ref individual item :>> operator : Alice;`（Boeing.sysml）のように、
// `ref`が`individual`より前に来る語順も実在する（既存の`individual ...
// ref`という語順とは逆）。`isRefPre`という別スロットをisIndividualの前に
// 追加して両語順を受理する（2026-08-28、730件回帰チェックで発見）。
// `item concerns[*]: Concern;`（CoSMAPackage.sysml）のように、名前の直後に
// 多重度、その後に型節という順序もある（partUsage/requirementUsageと
// 同じpreMult/postMult設計。2026-08-28、730件パース失敗の要因分析で発見）。
// `#fmea item 'Glucose Meter in Use' : 'Glucose FMEA Item' { ... }`
// （14c-Language Extensions.sysml）のように、`#Type`前置メタデータ注釈を
// 持つことがある。itemDefと同じ`visibilityIndicator? prefixMetadataAnnotation*
// ...`の順序（visibilityIndicatorの直後）に置く（partUsageのモディファイア
// 順序修正で判明した通り、順序がずれるとitemDefの`item def`代替との
// あいまい性に負けるため。2026-08-31、add_itemusage_prefix_metadata対応中に
// 発見）。
itemUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'item' simpleName?
      // `item redefines payload [0..1] : BottomlessGiftBag;`（再定義の後ろに多重度。advent-of-sysml-v2）
      // `item boundingBox : ShapeItems::Box [1] :> boundingShapes { ... }`
      // （DontPanic-SysMLv2-Batmobile.sysml）のように、型節が`::`修飾型名を
      // 取ることがある（単一`ID`のままでは受理できない。2026-08-28、730件
      // パース失敗の要因分析で発見）。`typeRef`という専用ラベルを使う
      // （_usage_keyword_nodeが自動で読む）。
      // `item i7: PartDef, AttDef;`（ItemUsage_invalid.sysml）のように、
      // 型節がカンマ区切りの複数型を取ることがある（従来単一型のみ
      // だった。extraTypeRefsも_usage_keyword_nodeが自動で読む。2026-09、
      // 参照実装比較レポートで発見）。
      featureTail
      ( partBody | ';' )
    ;

// `requirement`キーワードをusageとして使う形（`requirementDef`ではない）。
// 例: `ref requirement :>> self: RequirementCheck;`・`abstract
// requirement subrequirements[0..*] :> requirementChecks, constraints
// { ... }`（Requirements.sysml）、`requirement originalRequirements[*]
// { ... }`（パッケージ直下の裸usage、DerivationConnections.sysml）。
// itemUsageと同型の設計を使う。`concern`キーワード（`concern def
// ConcernCheck { ref concern :>> self: ConcernCheck; }`、Requirements.sysml
// のみ・2件）も構造が完全に同一。
// `requirement <C1> rangeRequirementSmall :> smallEVRequirement : RangeRequirement
// { ... }`（EVSample.sysml）のように、ShortName注釈（山括弧の短縮名）を
// 持つことがある（2026-08-28、参照実装比較レポートP1-1で発見。公式コーパス
// で87件）。
// `#goal requirement deliverPayload { ... }`（RequirementMetadataExample.sysml）
// のような`#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
// `variation requirement r { variant requirement r1; }`
// （VariabilityTest.sysml）のように、Variability機能の先頭修飾子がここにも
// 付く（partDefと同じ理由、2026-08-28）。
// `requirement goals[1..*] : Goal;`（CoSMAPackage.sysml）のように、名前の
// 直後に多重度、その後に型節という順序もある（partUsage/portUsageと同じ
// preMult/postMult設計。2026-08-28、730件パース失敗の要因分析で発見）。
requirementUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'requirement' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName?
      // `requirement references vehicleMass1 { ... }`（8-Requirements.sysml
      // L162）のように、名前無しの`requirement`直後に`references`
      // キーワード（connectionEndMemberのdirectKindと同じ記号的な同義語）+
      // 参照先が続くこともある（2026-08-29、
      // add_requirementusage_references_form対応中に発見）。
      ('references' referenceTarget=namespacePath)?
      // `typeRef`という専用ラベルを使う（無ラベルの`ID`のままだと、上のshortName
      // （ID|QUOTED_NAMEの代替）と合わせて`ctx.ID()`が2件のリストを返すように
      // なり、`_usage_keyword_node`側の単純な`ctx.ID()`呼び出しと衝突するため）。
      // `requirement <'1.0'> r10 : R1def, R11def;`（RequirementUsage_Invalid.
      // sysml）のように、型節がカンマ区切りの複数型を取ることがある
      // （calculationUsageと同じ理由。2026-08-28、730件パース失敗の要因
      // 分析で発見）。
      // `requirement uavSystemRequirements : DSRE::TextualRequirements::
      // UAVSystemRequirements { ... }`（The-SysMLv2-Book-DroneSystemModel-
      // Example.sysml）のように、型節が3階層以上の`::`修飾名を取ることも
      // あるため、`ID`単体ではなく`namespacePath`を使う（2026-08-29、
      // add_actorusage_namespacepath_type対応中に連鎖的に発見）。
      // `ref requirement requirementVerifications : RequirementCheck[0..*]
      // = obj.requirementVerifications { ... }`（VerificationCases.sysml）
      // のようにインライン値代入を伴う形も存在する（subjectUsageと同じ位置）。
      featureTail
      ( partBody | ';' )
    ;

concernUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'concern' simpleName?
      featureTail
      ( partBody | ';' )
    ;

// `subject subj :>> Case::subj;`（AnalysisCases.sysml/UseCases.sysml/
// VerificationCases.sysml等）・`subject studyAlternatives : Anything[1..*]
// { ... }`（TradeStudies.sysml）・`subject subj default Case::result;`
// （Cases.sysml、objective本体内のネスト）・`subject subj =
// VerificationCase::subj;`（VerificationCases.sysml、同じくネスト）の
// ように、`subject`/`objective`はitemUsageと同型の設計に加え、
// attributeUsageと同じインライン`= expression`値代入も持つ。
subjectUsage
    : visibilityIndicator? isAbstract='abstract'? isRef='ref'? prefixMetadataAnnotation* 'subject' postAnnotations+=prefixMetadataAnnotation* simpleName?
      // `subject miningcorporation : Domain::MiningCorporation;`
      // （MiningCorporationRequirementsDecl.sysml等）のように、型節が`::`
      // 修飾型名を取ることがある（itemUsageと同じ理由で追加。2026-08-28、
      // 730件パース失敗の要因分析で発見）。
      featureTail
      ( partBody | ';' )
    ;

// `stakeholder s : S;`・`stakeholder s1;`（ViewTest.sysml/
// Annex_A_VehicleViews.sysml等）のように、`concern def`本体内で使われる
// stakeholder宣言（subjectUsageと同型の設計。2026-08-28、730件パース
// 失敗の要因分析で発見）。
stakeholderUsage
    : visibilityIndicator? isAbstract='abstract'? isRef='ref'? prefixMetadataAnnotation* 'stakeholder' postAnnotations+=prefixMetadataAnnotation* simpleName?
      featureTail
      ( partBody | ';' )
    ;

// `actor driver : RoadUser;`・`actor passengers : Person[0..4];`
// （TrafficLightIntersectionRequirements.sysml/Use Case Definition
// Example.sysml等）のように、`use case def`本体内で使われるactor宣言
// （subjectUsageと同型の設計、2026-08-28、730件パース失敗の要因分析で
// 発見）。
// `actor hostileShip : Domain::HostileShip;`（UseCasesHull.sysml）のように、
// 型節が`::`修飾名を取ることがある（従来は単一segmentのIDのみで、
// stakeholderUsage（同型の姉妹規則）とも非対称だった。2026-08-29、
// 235件パース失敗の要因分析で発見）。
// `actor #B a;`（SemanticMetadata_valid.sysml(xpect) L38）のように、
// `#Type`前置メタデータ注釈が`actor`キーワードの直後（名前の前）に
// 来ることがある（他の多くの規則とは異なり、キーワードより前ではない
// 位置。2026-08-29、add_generic_tag_def_usage_shorthand対応中に発見）。
actorUsage
    : visibilityIndicator? isAbstract='abstract'? isRef='ref'? prefixMetadataAnnotation* 'actor' postAnnotations+=prefixMetadataAnnotation* simpleName?
      featureTail
      ( partBody | ';' )
    ;

objectiveUsage
    : visibilityIndicator? isAbstract='abstract'? isRef='ref'? prefixMetadataAnnotation* 'objective' simpleName?
      featureTail
      ( partBody | ';' )
    ;

// `enum def X { ... }`（4ファイルで使用: ModelingMetadata.sysml/
// RiskMetadata.sysml/SysML.sysml/VerificationCases.sysml）。他の_defと
// 同じくinheritanceClause?を許すが（`enum def LevelEnum :> Level { ... }`)、
// bodyは`partBodyElement`ではなく専用のenum-literal（3種類の形状が
// 混在）を持つ。
// `#Security enum def ClassificationLevel { ... }`（MetadataTest.sysml）
// のような`#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
enumDef
    : visibilityIndicator? prefixMetadataAnnotation* 'enum' 'def' simpleName? inheritanceClause? ( enumBody | ';' )
    ;

enumBody
    : '{' enumBodyElement* '}'
    ;

enumBodyElement
    : documentationStmt
    | bareDocComment
    // `enum red { :>> val = 0; }`（EnumerationTest.sysml）のように、
    // enumLiteralの本体内で継承した属性を再定義する裸の`:>> name = expr;`
    // 値束縛リデファイン文が使われる（partBodyElement等では既にvalueBindingStmt
    // を含むが、enumBodyElementには未登録だった。2026-08-28、730件パース
    // 失敗の要因分析で発見）。
    | valueBindingStmt
    // `enum def E { @M; e1; }`（列挙の定義の本体のメタデータ。参照実装は受理する、2026-10-23）
    | metadataUsage
    | commentStmt
    | textualRepresentationStmt
    | enumLiteral
    ;

// (a) `enum 'literal';`という明示的キーワード形、(b)/(c) 裸の名前に
// 値代入または本体が続く形、のいずれも受理する。
// `uncl : ClassificationLevel = 0;`（MetadataTest.sysml、pilot-implementation
// 生データ）のように、列挙子自体が型節（`: Type`）を伴うことがある
// （2026-08-28、730件回帰チェックで発見）。
// `#Security enum secret : ClassificationLevel = 2;`（MetadataTest.sysml）
// のような`#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見。
// extend_hash_prefix_annotation_and_bare_ref_featureで他規則へは拡張済み
// だったがenumLiteral自体を見落としていた）。
// `= 60.0;`（EnumerationTest.sysml、`enum def SizeChoice { = 60.0; = 70.0;
// = 80.0; }`の各行）のように、名前自体を省略した無名リテラルもある
// （2026-08-29、730件ベースライン154件エラー要因分析で発見。値代入形
// [enumLiteralValue]のみで確認、body形[enumLiteralBody]は名前必須の
// ままとする）。
enumLiteral
    // 参照実装では、列挙の値はほかの宣言と同じ使用（`enum` は省ける）で、名前・型・多重度・特化・値のどれも書け、
    // 本体にも普通の要素を書ける（2026-12-27。以前は値と本体だけだった）
    : visibilityIndicator? prefixMetadataAnnotation* 'enum'? simpleName? featureTail ( partBody | ';' )
    ;

// `enum color : ColorKind;`・`enum color1 = ColorKind::blue;`・
// `enum size: SizeChoice = 60.0;`（EnumerationTest.sysml）のように、
// package/part本体直下で`enum def`ではなく`enum`単体キーワードで
// 既存のenum定義から値を導入するEnumerationUsageが使われる
// （enumLiteralと同型だが、`enum`キーワードを必須にすることでpackage/
// partBodyElementの他の代替との曖昧性を避ける。`enumLiteral`自体は
// `enum`キーワード省略も許すため、enumBodyElement専用のまま据え置く。
// 2026-08-29、730件ベースライン154件エラー要因分析で発見）。
// `enum redColor redefines red { }`（DroneModelLogical.sysml）のように
// 型節前にredefine節を持ち、`enum e3 : E, EE;`（EnumerationUsage_invalid.sysml）
// のように型節がカンマ区切り複数型を取りうる（他のUsage規則と同じ設計。
// 2026-09、参照実装比較レポートで発見）。
enumUsage
    // `enum typesOfCAs [*] : TypesOfCA;`（名前の後の多重度）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    : visibilityIndicator? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? prefixMetadataAnnotation* 'enum' simpleName?
      featureTail
      ( enumBody | partBody | ';' )
    ;

// --- attribute definition (8.2.2.6) ---------------------------------------------
// 参照: SysML.xtext の`AttributeDefinition`。PartDefinition/ItemDefinitionと同型
// （bodyも同じDefinitionBodyフラグメント経由）なので、partBodyElementを流用する。
// `variation attribute def DiameterChoices :> Diameter { ... }`
// （Variation Definitions.sysml）のように、Variability機能の`variation`/
// `variant`先頭修飾子がここにも付く（partDefと同じ理由、2026-08-28）。
attributeDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? prefixMetadataAnnotation* 'attribute' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// 本体 `{ … }`。種類ごとの規則に直接書くと、`;` や `}` で要素が終わるたびに、本体を書いた規則の数（約 75）だけ
// 「次の要素の始まり」を調べる。初回のパースの大半がこの計算だったので、本体は 1 つの規則にまとめる（2026-12-27）。
partBody
    : '{' partBodyElement* '}'
    ;

partBodyElement
    : attributeUsage
    | attributeDef
    // `part def Camera { private import PictureTaking::*; ... }`
    // （camera.sysml）のように、`import`文は型定義スコープに閉じた形でも
    // 使われる（従来はpackage直下限定だった。2026-08-28、730件パース
    // 失敗の要因分析で発見）。
    | importStmt
    // `view structure : GeneralView { expose
    // TrafficLightIntersection::intersectionInstance; ... }`
    // （Views.sysml）のように、`exposeStmt`はview/viewpoint本体
    // （partBodyElement経由）でも使われる（従来はpackage直下限定だった。
    // 2026-08-28、730件パース失敗の要因分析で発見）。
    | exposeStmt
    | filterStmt
    | partUsage
    | flowUsage
    | connectUsage
    | connectionUsage
    // `port def OilPort { port def OilIO { in oil : Oil; } port oilIn : OilIO; }`
    // のように、定義の本体の中にも`port def`を入れ子で書ける（DefinitionBodyItem
    // は任意のDefinitionElementを取る。参照実装で0件を確認。2026-09-25、
    // Viewerで報告）。`def`はキーワードなのでportUsageの名前と衝突しない。
    | portDef
    | portUsage
    | bindingConnector
    | successionStmt
    | bareFirstStmt
    | bareThenStmt
    | documentationStmt
    // `assert constraint x_constraint { rep inOCL language "ocl" /* ... */ }`
    // （TextualRepresentationTest.sysml）・`action def setX { ... language
    // "alf" /* ... */ }`（同、actionBodyElement経由でpartBodyElementに
    // 委譲される）のように、textualRepresentationStmt（`rep`/`language`）は
    // 従来packageBodyElementにしか登録されておらず、action定義本体等に
    // ネストすると失敗していた（2026-08-29、730件ベースライン154件エラー
    // 要因分析で発見）。
    | textualRepresentationStmt
    | valueBindingStmt
    | featureUsage
    | featureDef
    | bareDocComment
    | aliasStmt
    | assertConstraintUsage
    // `satisfy requirement viewpointConformance by that { ... }`
    // （`view def`本体内にネスト、Views.sysml）のように、
    // `satisfyRequirementUsage`/`requireUsage`はpartBodyElement内にも
    // 書ける。
    | satisfyRequirementUsage
    // `verify requirement : R;`（objective本体内、VerificationTest.sysml）・
    // `verify r;`（同）のように、`verifyRequirementUsage`もpartBodyElement
    // 内に書ける（2026-08-28、730件パース失敗の要因分析で発見）。
    | verifyRequirementUsage
    | requireUsage
    | enumDef
    | enumUsage
    // `analysis def`/`calc def`/`constraint def`等の本体（partBodyElement）
    // 内に、対応するusageキーワード（`ref analysis self ...;`等）を書く形が
    // 公式コーパスで広く使われているため、この6規則はpartBodyElementにも
    // 登録する。itemUsage・actionUsageStmtも同様にpart本体内で使われる。
    | caseUsage
    | analysisCaseUsage
    | verificationCaseUsage
    | useCaseUsage
    | calculationUsage
    | constraintUsage
    // `private calc def Linear { ... }`（SampledFunctions.sysml、別のcalc
    // def本体内にネスト）のように、calculationDef/constraintDefは
    // calcBodyElementが委譲するpartBodyElementにも登録する。
    | calculationDef
    | constraintDef
    | itemUsage
    // `action def VehicleStartup { ... item def VehicleOnSignal; ... }`
    // （SysML v2 Spec Annex A SimpleVehicleModel.sysml:1412）のように、
    // action/part本体内に`item def`を直接書く形がある。itemUsageは登録済み
    // だったがitemDefは未登録で、`item`までがitemUsageに食われて`def`が
    // extraneous inputになっていた（attributeUsage/attributeDefが両方
    // 登録されているのと同じ非対称性。2026-09-04、比較レポートv2 §v2-6 G4。
    // 参照実装は同ファイル全体に対して診断0件＝この記法を受理する）。
    | itemDef
    | actionUsageStmt
    // `for i in 1..powerProfile->size()-1 { ... }`（10d-Dynamics
    // Analysis.sysml、analysis def本体内）のように、ifActionStmt・
    // 匿名while/loopアクション・for-loopアクションもactionUsageStmtと
    // 同様にanalysis/calc/constraint def等の本体（partBodyElement経由）
    // にネストして使われる（2026-08-29、連鎖的に発見）。
    | ifActionStmt
    | loopActionStmt
    | forLoopActionStmt
    // `subject`/`objective`/`actor`/`stakeholder`は常に別のcase/analysis/
    // requirement/objective/concern定義の本体内にネストして使われる
    // （公式コーパスに例外なし）ため、partBodyElementのみに登録する。
    | subjectUsage
    | objectiveUsage
    | actorUsage
    | stakeholderUsage
    // `view def V { ref view :>> self : View; ... }`（Views.sysml）のように、
    // view/viewpoint/renderingの各定義本体内にネストして使われるため
    // partBodyElementにも登録する。
    | viewUsage
    | viewpointUsage
    | renderingUsage
    | renderStmt
    // `in ref :>> alternatives = studyAlternatives;`（TradeStudies.sysml）
    // のように、direction付きのパラメータ宣言がobjective/subject usage
    // 本体にネストして使われる。
    | actionParameter
    // `requirement`/`concern` usage・definitionがrequirement def本体
    // （partBodyElementへ委譲済み）内にネストして使われる。
    | requirementUsage
    | concernDef
    | concernUsage
    // `in event occurrence sourceEvent [1] default thisConnection.start
    // { ... }`（Flows.sysml）のようにメッセージ接続本体（partBodyElement）
    // 内にネストして使われる形もあるため、ここにも登録する。
    | eventOccurrenceUsageStmt
    // `in occurrence terminatedOccurrence[1] { ... }`（Actions.sysml、
    // action def本体内にネスト）のように、occurrenceUsageはpartBodyElement
    // 内にも書ける。
    | occurrenceUsage
    // `succession causalOrdering first [nCauses] ... then [nEffects] ...
    // { ... }`（connectionDef本体内にネスト）。
    | successionUsage
    // `end occurrence source: Occurrence :>> Message::source,
    // FlowTransfer::source;`（Flows.sysml、flow def本体内にネスト）の
    // ように、connectionEndMemberはconnectionBodyElementだけでなく
    // partBodyElement内にも書ける。
    | connectionEndMember
    // `abstract ref state exhibitedStates: StateAction[0..*] :>
    // stateActions, performedActions { ... }`（Parts.sysml、part def
    // 本体内にネスト）のように、stateUsageはstateBodyElementだけでなく
    // partBodyElement内にも書ける。
    | stateUsage
    // allocationUsage/messageUsageもpackage直下だけでなくpartBodyElement内
    // に書けるため登録する。
    | allocationUsage
    | messageUsage
    // interfaceUsageも同様にpartBodyElement内に書けるため登録する。
    | interfaceUsage
    // `part 'フロントカメラ' { perform action '外界の映像を出力する'
    // { ... } }`（adas-sysmlv2-main、実モデル）のように、part usageは
    // 直接performActionUsageを持てる（公式仕様）ため登録する。
    | performActionStmt
    // `requirement '意図しない車線逸脱の予防' { dependency ... to
    // ...::...; }`（adas-sysmlv2-main、実モデル）のように、
    // dependencyStmtはpartBodyElement（requirementBodyElementが委譲する
    // 先）内にも書ける。
    | dependencyStmt
    // `part def SomeDevice { state def DeviceLifecycle { ... } }`
    // （smart-home-complex.sysml）のように、ネストした状態機械定義
    // （`state def`）はstateUsage（914行目）と同じくpartBodyElement内にも
    // 書ける。公式SysML v2比較評価（2026-08-28、
    // eval/SYSML_LINTER_REFERENCE_COMPARISON_REPORT.md §P1-3）で発見。
    | stateDef
    // `part def Vehicle { timeslice assembly; snapshot delivery { ... } }`
    // （Time Slice and Snapshot Example.sysml）のように、portion usage
    // （snapshot/timeslice）はpackageBodyElementだけでなくpartBodyElement
    // 内にも書ける（2026-08-28、参照実装比較レポートP0-2で発見）。
    | portionUsageStmt
    // `individual occurrence def IO2 { individual io : IO1; }`
    // （IndividualTest.sysml）のように、individualUsageは
    // packageBodyElementだけでなくpartBodyElement内にも書ける
    // （2026-08-28、参照実装比較レポートP0-3で発見）。
    | individualUsage
    // `ref y { @Classified { ... } @Security; }`（MetadataTest.sysml）
    // のように、metadataUsage（`metadata X { ... }`および`@X { ... }`
    // ショートハンド）もpackageBodyElementだけでなくpartBodyElement内に
    // 書ける（2026-08-28、参照実装比較レポートP0-4で発見）。
    | metadataUsage
    // 定義の本体の中の定義（`viewpoint DefineLosses { view def LossTree { ... } }`、`part def P { part def Q; }`）。
    // 公式文法の DefinitionBodyItem はどの定義も持てる（3 つ目の held-out の m-scotti、2026-11-05）
    | partDef
    | actionDef
    | viewDef
    | viewpointDef
    | renderingDef
    | metadataDef
    | requirementDef
    | connectionDef
    | interfaceDef
    | allocationDef
    | flowDef
    | caseDef
    | analysisCaseDef
    | verificationCaseDef
    | useCaseDef
    | occurrenceDef
    | individualDef
    | interactionDef
    // `part def VehicleA { exhibit state 'vehicle states': 'Vehicle States'; }`
    // （5-State-based Behavior-1a.sysml）のように、exhibitStateUsageStmtは
    // packageBodyElementだけでなくpartBodyElement内にも書ける
    // （2026-08-28、参照実装比較レポートP1-2で発見）。
    | exhibitStateUsageStmt
    // `part def C { comment /* ... */ comment about CommentTest locale
    // "en_US" /* ... */ }`（CommentTest.sysml）のように、commentStmtも
    // packageBodyElementだけでなくpartBodyElement内にも書ける
    // （2026-08-28、参照実装比較レポートP1-5で発見）。
    | commentStmt
    // `part def Building { part def Floor { ... } }`
    // （smart-home-complex.sysml）のように、partDef自体もstateDef同様
    // partBodyElement内にネストして書ける（2026-08-28、730件回帰
    // チェックで発見）。
    | partDef
    // `part AHFN_LocalCloudDD_Seqs = ... { occurrence def
    // APIS_transfer_lifetime { ... } }`（AHFSequences.sysml）のように、
    // occurrenceDef自体もpartDef/stateDef/actionDefと同型にpartBodyElement
    // 内へネストして書ける（2026-08-29、235件パース失敗の要因分析で発見）。
    | occurrenceDef
    // `requirement def R { ... requirement def <'1'> A { ... } }`
    // （RequirementTest.sysml）のように、requirementDef自体も
    // requirementBodyElement（=partBodyElementに委譲）内へネストして
    // 書ける（2026-08-29、235件パース失敗の要因分析で発見。occurrenceDef
    // と同型のギャップ）。
    | requirementDef
    // `use case def X { then include use case detectThreat : DetectThreat
    // { ... } }`（UseCasesHull.sysml）のように、includeUseCaseUsage自体も
    // use case def/usage本体（partBodyElement経由）内に書ける（従来は
    // packageBodyElementにしか登録されておらず未対応だった。2026-08-29、
    // 235件パース失敗の要因分析で発見）。
    | includeUseCaseUsage
    // `include uc2;`（UseCaseTest.sysml）のように、`use case`キーワード
    // を省略した裸のinclude短縮形もuse case def/usage本体（partBodyElement
    // 経由）内に書ける（2026-08-29、235件パース失敗の要因分析で発見）。
    | bareIncludeStmt
    // `frame concern ProfitabilityConcern;`（BusinessCaseOpsCon.sysml）・
    // `frame 'Reduce the number of special parts';`
    // （DontPanic-SysMLv2-Batmobile.sysml）のように、requirement/concern/
    // viewpoint定義本体内でframed concern参照を宣言する`frame`文が完全に
    // 未実装だった（2026-08-29、235件パース失敗の要因分析で発見）。
    | frameStatement
    // `part def Module { interface def SensorLink { end source :
    // DataPort; end target : DataPort; } }`（synthetic-100.sysml）の
    // ように、interfaceDef自体もpartDef等と同型にpartBodyElement内へ
    // ネストして書ける（従来packageBodyElementにしか登録されておらず
    // 未対応だった。同ファイルの`end`メンバー宣言自体は既存の
    // connectionEndMember経由で既に対応済み。2026-08-29、235件パース
    // 失敗の要因分析で発見）。
    | interfaceDef
    // `part def B { package P { } }`（PartTest.sysml）のように、packageDef
    // 自体もpartDef/occurrenceDef/requirementDef/interfaceDefと同型に
    // partBodyElement内へネストして書ける（2026-08-29、
    // add_direction_prefix_to_featureusage対応中に連鎖的に発見）。
    | packageDef
    ;

// `frame`文（FramedConcernMembership）。requirement/concern/viewpoint
// def・viewpoint usageの本体（いずれもpartBodyElement経由）で使われる。
// `frame concern X;`という`concern`キーワード付き形と、`frame 'Name';`・
// `frame c;`という省略形の両方がある。`frame c3[0..*];`のように多重度、
// `frame concern hs : HomeSafety;`のように型節も付きうる。
frameStatement
    // `frame concern :DD_STAKEHOLDERNEEDS::LowDeliveryCost;`（名前の無い形）・
    // `frame problemStatement :>> Project::stakeholderNeeds::problemStatement :> PRJ::problemStatement;`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    // `frame StakeholderReqPkg::CommandValidation;`・`frame WorkoutUsabilityNeed { ... }`（3 つ目の held-out、
    // Bruce Douglass の書籍の例。修飾名の参照と本体。参照実装は構文エラーを出さない。2026-11-05）
    // 参照（`frame c;`）と宣言（`frame concern c;`）。値を書けるのは宣言だけ（参照実装で確認、2026-12-27）
    : 'frame' ref=namespacePath allocationTail ( partBody | ';' )
    | 'frame' isConcern='concern' simpleName? featureTail ( partBody | ';' )
    ;

// 公式コーパスには`ref self: Part :>> Item::self;`や`ref stateSpace:
// StateSpace;`のように、part/port/attribute/item等の型種別キーワードを
// 一切伴わない裸のfeature宣言が多数存在する(58ファイル中18〜23ファイルで
// 使用)。attributeUsage/partUsage/portUsageと同じ設計(visibility・ref・
// 名前省略・型節前後の:>/:>>節)をキーワード無しでも使えるよう、他のusage
// 規則と並列の独立した規則にしてある(alt順序上はfeatureUsageを最後に
// 置いているが、他の規則がいずれも固有のキーワードを要求するため、ANTLRの
// full-context予測により曖昧性は生じない)。型節は`SysML::Usage`のような
// 修飾名を許すためID単体ではなくnamespacePathを使う。`as Type`型キャスト・
// `meta`式を伴う値束縛(`ref :>> baseType = causes as SysML::Usage;`)は
// 本規則のスコープ外(既存のexpression規則が対応していないため)。
// featureUsage/partUsage/portUsage/attributeUsageの4規則共通で、
// (1) redefine/subsets節をtextualキーワード(`redefines`/`subsets`。
// `:>`/`:>>`の記号形の同義語)でも書ける、(2) 1宣言に複数のredefine/
// subsets節を連続して書ける形(例: `causes[1..*] :>> causes :>
// participant { ... }`)に対応するため、preKind/preTarget・
// postKind/postTargetは`*`(0個以上、`+=`によるリスト収集)、
// (3) `abstract`のきょうだいである`constant`修飾子も持つ。
// `ref :>> ownedPerformances::this, subperformances::this default
// that.that;`（Views.sysml、`requireUsage`本体内にネスト）のように、
// itemUsage/subjectUsage/requirementUsage等と同じ`default`値節も
// 同じ位置に持つ。
// `ref :>> baseType = causes as SysML::Usage;`（CauseAndEffect.sysml）
// のように、他のusage規則（item/attribute/requirement等）と同じ`=`値代入
// も持つ。
// `ref sentMessage :>> sentTransfer: MessageTransfer, MessageAction
// { ... }`（Actions.sysml）のように、型節がカンマ区切りの複数型を取る
// ことがあるため、専用ラベル`typeList=namespacePathList`を使う。
// `private ref #Classified #Security z1;`・`abstract #Classified z2;`
// （MetadataTest.sysml）のように、`#Type`プレフィックス注釈は他の
// 修飾子（visibility/abstract/constant/ref）の後、名前の前に置かれる
// （2026-08-28、730件回帰チェックで発見）。
// `#cause causeA ::> a;`（CauseAndEffectExample.sysml）のように、型
// キーワードを一切伴わず`#Type`プレフィックス+名前+`::>`（`references`の
// 記号形同義語）のみで構成される裸のfeature宣言がpackage直下にある
// （2026-08-28、発見）。`::>`はpreKind/postKindにも追加する
// （`_redefine_dict`側でsubsets/redefinesとは別の"references"種別へ
// 正規化する）。
// `variant q;`/`variant manualTransmission;`/`variant '4cylEngine';`
// （VariabilityTest.sysml/Variation Usages.sysml/Variation
// Definitions.sysml）のように、型キーワードを伴わない裸のvariant参照
// （既存のfeatureUsageの裸形をそのまま使う）にもVariability機能の先頭
// 修飾子が付く（2026-08-28）。
featureUsage
    : visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? prefixMetadataAnnotation*
      // `#systemObjective <'OBJ-B1'> 'Market Leader' { ... }`
      // （ForestFireDetectionSystemModel.sysml）のように、キーワード無し
      // 汎用usage形もShortName注釈を持ちうる（partDef/itemDef等の*Def
      // 規則と同型。2026-09、参照実装比較レポートで発見）。
      ('<' shortName=(ID | QUOTED_NAME) '>')?
      simpleName?
      // `ref presidentOfCountry[0..1] : Person :> presidentOfCountry.asPresident;`
      // （JohnIndividualExample.sysml）のように、型節の前にも多重度が付く
      // ことがある（partUsage/actionUsageStmtと同型のpreMult/postMult順序、
      // 2026-08-28、730件パース失敗の要因分析で発見）。
      // `#servicedd serviceDiscovery:~ServiceDiscoveryDD ;`
      // （AHFNorwayTopics.sysml）のように、キーワード無しの汎用usage形でも
      // 共役（`~`）修飾型節を取ることがある（portUsageと同型。2026-08-29、
      // add_ahfnorwaytopics_composite_gaps対応中に発見）。
      featureTail
      ( partBody | ';' )
    // `variant Q::v;`・`variant a.b { ... }`（既存の usage への参照。2026-12-27）
    | visibilityIndicator? variability='variant' prefixMetadataAnnotation* ref=namespacePath
      featureTail
      ( partBody | ';' )
    ;

// KerML.xtext の Feature 系usage宣言（`part a : A;`）。part def同様、
// 本体（ネストしたusage/connect等）を持てる（`part x : A { part y : B; }`）。
// attributeUsageと同じredefinition機能一式（visibility・名前省略・型節
// 前後の:>/:>>節・body内の値束縛リデファイン文）を持つ。加えて`ref`
// （非所有・参照意味の修飾子。`ref part actors : Part[0..*] :> parts;`の
// ように使う）も持つ。redefine対象は`SpatialItem::localClock`のように
// `::`修飾名で書かれることが多いため、qualifiedNameListではなく
// namespacePathListを使う。
// `ref part this : Part :>> Action::this, ownedPerformances::this =
// that as Part { ... }`（Parts.sysml）のように、他のusage規則と同じ
// `=`値代入も持つ。
// `part 'LDW制御スイッチ' : Parts::'OnOffスイッチ' { ... }`
// （adas-sysmlv2-main、実モデル、7件）のように、型節が`::`区切り
// （他パッケージ参照）を伴う場合もある（公式コーパスでは0件、実モデル
// 特有）ため、型節は`ID`単体ではなく`namespacePath`（`.`/`::`両方受理）
// を使う。
// `individual part p : IP1;`/`individual part :>> p : IP2;`
// （IndividualTest.sysml）のように、`individual`はusage側にも付く
// プレフィックス修飾子（2026-08-28、参照実装比較レポートP0-3で発見）。
// `part <'1'> b: B;`（PartTest.sysml）のように、ShortName注釈（山括弧の
// 短縮名）を持つことがある（2026-08-28、参照実装比較レポートP1-1で発見）。
// `part missions[1..*] : Mission;`（CoSMAPackage.sysml）のように、名前の
// 直後に多重度、その後に型節という順序もある（portUsageのpreMult/postMult
// と同じ設計）。`part subcomponents : MassedComponent [*] default null;`
// （同ファイル）のように、値代入節の後に`default`節（既定値。
// attributeUsageと同じ意味）も取りうる（2026-08-28、730件回帰チェックで
// 発見）。
// `variation part v : P { variant q { ... } }`（VariabilityTest.sysml）・
// `variation part transmission : Transmission[1] { variant
// manualTransmission; variant automaticTransmission; }`（Variation
// Usages.sysml）のように、Variability機能の先頭修飾子がここにも付く
// （partDefと同じ理由、2026-08-28）。
// `private #Classified #Security part z1;`（Metadata_valid.sysml(xpect)）
// のように、visibilityIndicatorがprefixMetadataAnnotation*より前に来る
// 語順もある。partDefと同じ`visibilityIndicator? variability?
// prefixMetadataAnnotation* ...`という順序に統一する（従来の逆順のままだと
// この入力でpartDefの`part def`代替とのあいまい性に負け、`def`不足の
// エラーになっていた。2026-08-29、
// add_partusage_metadata_prefix_order対応中に発見）。
// `part tgs1 ::> TGS[0];`のように、pre/postKindは`::>`とそのtextual形
// `references`（ReferenceSubsetting）も取る。これはpartに限らず全usageに
// 共通（FeatureSpecialization）なので、pre/postKindを持つusage規則すべてに
// 同じ2つを足した（2026-09-25、参照実装で38規則とも0件を確認。Viewerで報告）。
// 例外は2つ: requirementUsageは名前直後に専用の`references`分岐を持つので
// 型節前のリストには`::>`だけ、connectionEndMemberは専用のdirectKindを
// 持つので触らない。
partUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'part' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName?
      // `part crew[1..*] : Astronaut, LogicalComponentsPackage::Crew :>>
      // crew;`（MissionPackage.sysml）のように、型節がカンマ区切りの複数型を
      // 取ることがある（calculationUsageと同じ理由。2026-08-28、730件
      // パース失敗の要因分析で発見）。
      // `part nnDashboard redefines dashboard defined by NaughtyNiceDashboard;`（`defined by` は `:` と同じ）（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
      featureTail
      ( partBody | ';' )
    ;

// 型参照は`::`区切りの`namespacePath`を許可する（例:
// `attribute powerLevel : ScalarValues::Real;`。namespacePathは
// `ID ('::' ID)*`でID単体も含む）。
// attribute usageは以下の要素を自由に組み合わせて使う（同一行で複数同時に
// 使われるケースが大半）:
// - visibilityIndicator（`private attribute lengthPF: ...`。現状importにしか無かった）
// - ローカル名の省略（`attribute :>> num: Real;`。1,143件）
// - `:>`/`:>>`（サブセット/リデファイン）節。名前の前（`attribute :>> num: Real;`）にも
//   型の後（`attribute staticPressure: PressureValue :> scalarQuantities { ... }`）にも
//   現れうるため、型節の前後どちらにも独立したスロットを設ける（両方同時に現れる実例は
//   確認していないが、文法上どちらか一方だけが埋まる分には曖昧性は生じない）
// - body内の値束縛リデファイン文（`:>> quantity = isq.L;`。2,319件、最多）。これは
//   既存のどの規則にも対応が無い新規のbody要素種別のため、attributeBodyElementとして
//   新設し、通常のネストしたattributeUsageと併用できるようにする。
// 公式コーパス（`ISQBase.sysml`等5ファイル）に`attribute <isq>
// 'International System of Quantities': SystemOfQuantities`のように、
// 'attribute'キーワード直後・名前の前に`<shortName>`という短縮名注釈が
// 付く形がある（attributeUsage限定で観測）。型節も同様に、`attribute
// 'hedströmNumber': 'HedströmNumberValue' :> ...`のようにQUOTED_NAME形式の
// 型名（記号を含む型名）を使う例があるためnamespacePathと並列で許容する。
// 型節・多重度に続けて`= expression`というインライン値代入を書ける形
// （例: `attribute xUnit : LengthUnit = mRefs#(1);`。公式コーパスで
// 8ファイル使用）。既存のvalueBindingStmt（body内の`:>> name = expr;`と
// いう値束縛"リデファイン"文）とは別に、宣言と同時に値を代入する単純な形。
// `default`値節（例: `attribute isBound: Boolean[1] default false;`）は
// 既存のインライン`= expr`（固定値の代入）とは意味が異なる（既定値。
// 再定義や継承先で上書きできる）ため別のスロットとして持つ。公式コーパスで
// post-redefine節の後に置かれる実例（`... :> scalarQuantities default 0
// [m]`）があるため、この位置に置く。
// redefine対象は`attribute unit :>> UnitPowerFactor::unit = ...;`のように
// `::`修飾名も取りうる（`.`修飾の実例は0件）ため、`namespacePathList`
// （`::`区切り、part/port/featureUsageと同じ）を使う。
// `attribute <K> kelvin : ThermodynamicTemperatureUnit,
// TemperatureDifferenceUnit { ... }`（SI.sysml/USCustomaryUnits.sysml）の
// ように、型節（`:`の後）でカンマ区切りの複数型を取ることがあるため、
// `typeList=namespacePathList`という専用ラベルを使う（`namespacePathList`は
// 既にカンマリスト対応済み。preTarget/postTargetの`+=namespacePathList`
// とは別ラベルのため干渉しない）。
// `derived attribute isReference : Boolean[1] ...`（SysML.sysml）のように、
// attributeUsageにも`derived`修飾キーワードが付く実例がある（itemUsageと
// 同じ位置）。
// `derived constant ref attribute y :> x;`（PartTest.sysml）のように、
// attributeUsageにも他のusage系規則と同じ`ref`修飾子が付きうる
// （2026-08-28、730件回帰チェックで発見。それまでisRefが未実装だった）。
// `#mop attribute totalPower redefines totalPower = ...;`
// （smart-home-complex2.sysml）のような`#Type`プレフィックス注釈も同時に
// 発見（P0-4の継続）。
// `variant attribute diameterSmall = 70[mm];`（Variation Definitions.sysml）
// のように、Variability機能の先頭修飾子がここにも付く（partDefと同じ理由、
// 2026-08-28）。
// `attribute occurs[0..1]: Real;`（14c-Language Extensions.sysml）のように、
// 名前の直後に多重度、その後に型節という順序もある（partUsage/itemUsageと
// 同じpreMult/postMult設計。2026-08-28、730件パース失敗の要因分析で発見）。
attributeUsage
    : visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'attribute' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName?
      // `attribute ::> m = ms.totalMass;`（CalculationTest.sysml）のように、
      // redefineトークン一覧に`::>`（featureUsage/connectionEndMember等には
      // 既にある`references`の記号形同義語）が欠けていた（2026-08-29、
      // add_attributeusage_triple_colon_gt_redefine対応中に発見）。
      // `attribute i : ScalarValues::Integer := 0;`（StructuredControlTest.sysml、
      // AssignmentTest.sysml）のように、`=`（再定義できない束縛値）とは別に
      // `:=`（初期値、下流で変更可能）という代入演算子も使われる
      // （2026-08-28、730件パース失敗の要因分析で発見）。
      // `attribute m default = 10;`・`attribute mass redefines Vehicle::mass
      // default = 1750 [kg] { ... }`（DefaultValueTest.sysml、1c-Parts Tree
      // Redefinition.sysml）のように、`default`キーワードの直後に`=`を
      // 挟むことがある（従来`default`直後に式を直接置く形しか無かった。
      // 2026-08-29、730件ベースライン154件エラー要因分析で発見。`default`
      // 節を持つ規則全般に同じ`'='?`を追加した）。
      featureTail
      ( partBody | ';' )
    ;
// 専用のattributeBodyElement規則は持たず、他のusage（part/port）と同じ
// partBodyElementを共有する（partBodyElementはvalueBindingStmtも含むため、
// ネストしたattributeUsage/値束縛リデファイン文のいずれも書ける）。

// 値束縛リデファイン文（例: `:>> quantity = isq.L;`）。継承した機能を
// 再定義しつつ具体的な値を束縛する、KerMLの一般的なイディオム。
// linter.py側の対応チェックは無い（構文サポートのみ）。
// `:>> problemStatement := "...";`（DontPanic-SysMLv2-Batmobile.sysml）の
// ように、`=`だけでなく`:=`（初期値、下流で変更可能）代入演算子も使える
// （他の多くのfeatureUsage系規則ではすでに両方許可しているのと同型。
// 2026-08-31、add_valuebindingstmt_walrus_assign_operator対応中に発見）。
valueBindingStmt
    : kind=(':>' | ':>>') target=dottedName ('=' | ':=') value=expression ';'
    ;

// `[n..m]` に続けて `ordered`/`nonunique` 修飾子を付けられる
// （`part b : B[0..1] ordered nonunique;`）。`is_ordered`/`is_unique`は
// （8.2.2.6.6準拠の`multiplicity_part`/`owned_multiplicity`という深い
// 入れ子ではなく）既存の「レガシーsize辞書」にフラットに追加するだけの
// 単純な形にする（`_check_multiplicity`はis_ordered/is_uniqueを一切
// 読まないため、検証されない装飾的フィールドにとどまる）。
// `multiplicity_part`という別フィールド・別の深い入れ子構造
// （`_check_multiplicity_part`が読む形）は使用実績が無いため実装しない。
// `attribute ratio : RatioValue nonunique :> Quantities::scalarQuantities;`
// （CoSMAQuantitiesAndUnitsPackage.sysml）のように、`ordered`/`nonunique`
// 修飾子は明示的な多重度ブラケット`[...]`を伴わない裸の形でも使える
// （2026-08-28、730件回帰チェックで発見）。
multiplicitySpec
    : multiplicityBracket multiplicityModifiers?
    | multiplicityModifiers
    ;

multiplicityModifiers
    : ordered='ordered' nonunique='nonunique'?
    | nonunique='nonunique' ordered='ordered'?
    ;

// --- multiplicity (8.2.2.6.6) ---------------------------------------------------
// 参照: KerML.xtext の `MultiplicityRange = '[' (MultiplicityExpressionMember
// '..')? MultiplicityExpressionMember ']'`。
// `_check_rules`（linter.py:301）は `node["multiplicity"]` があれば
// `_check_multiplicity` を呼ぶ。同関数は3種類の入れ子形式に対応しているが
// （"multiplicity"型、"multiplicity_range"型、レガシーの"size"辞書型）、
// 最も単純な「レガシーsize辞書」形式（`{"size": {"min": ..., "max": ...}}`）を
// 使う。owned_multiplicity/multiplicity_range/multiplicity_expression_member
// という深い入れ子を作る `multiplicity_part` 経路（"ordered"/"nonunique"
// 修飾子も含む、より複雑な8.2.2.6.6準拠形式）は実装しない
// （ordered/nonuniqueは`_check_multiplicity_part`でも実質的な検証がなく、
// 実装コストに見合わないと判断）。
// `[n]`（単一値）は `min=max=n` として扱う。
multiplicityBracket
    : '[' lower=multiplicityBound '..' upper=multiplicityBound ']'
    | '[' bound=multiplicityBound ']'
    ;

// `succession [seBeforeNum] first ... then ...;`（Flows.sysml）・
// `succession causalOrdering first [nCauses] ... then [nEffects] ...;`
// （CausationConnections.sysml）のように、多重度の上下限が数値リテラルでは
// なく同一body内で宣言されたattributeを指す識別子（記号的多重度）である
// 形が実在する。
multiplicityBound
    : INT_LITERAL
    | REAL_LITERAL       // 自然数でないもの（`[1.5]`・`["a"]`・`[true]`）は `Must have a Natural value`
    | STRING_LITERAL
    | 'true'
    | 'false'
    | '*'
    | ID
    | ('$' '::')? (ID | QUOTED_NAME) ('::' (ID | QUOTED_NAME))+    // `[P::n]`
    | '$' '::' (ID | QUOTED_NAME)
    // `Real ['°C']`（単位のつもりの名前。参照実装は `Must have a Natural value`）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | QUOTED_NAME
    ;

// --- フェーズ2: connect (8.2.2.13) -----------------------------------------
// 参照: KerML.xtext の `fragment BinaryConnectorDeclaration` / `ConnectorEnd`。
// 公式文法では OwnedReferenceSubsetting は
// `referencedFeature = [SysML::Feature | QualifiedName]` であり、
// キーワードなしの qualifiedName をそのまま受け付ける（`connect a to b;`）。
// `connect 'ハンドルスイッチ'::'LDW制御スイッチ'.'LDW出力' to 'ADASコント
// ローラ'.'ADAS設定入力';`（adas-sysmlv2-main、実モデル）のように、
// 端点が`::`（パッケージ限定）と`.`（フィーチャアクセス）を混在させる
// 場合もあるため、共有規則`connectorEnd`（bindingConnector/
// successionStmt/successionUsage等でも使われ`qualifiedName`前提の既存
// 出力に依存するため変更しない）とは別に、`connectUsage`専用の
// `::`/`.`両対応版`connectorEndPath`を使う。
// `#multicausation connect ( ... );`（CauseAndEffectExample.sysml）のような
// `#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
// `#multicausation connect ( cause1 ::> causer1, cause2 ::> causer2,
// effect1 ::> effected1, effect2 ::> effected2 );`
// （CauseAndEffectExample.sysml）のように、2項の`A to B`形とは別に、
// 括弧で囲んだ3項以上のend列（n元connect、KerMLのNaryConnectorPart）も
// 存在する（2026-08-28、730件回帰チェックで発見）。
// `#causation connect b to d { @CausationMetadata { isNecessary = true;
// probability = 0.1; } }`（CauseAndEffectExample.sysml）のように、`;`
// 終端だけでなくbody（`{ ... }`）も持ちうる（2026-08-28、発見。以前は
// `;`終端のみだった）。
// `connect [0..1] lugBoltJoints to [1] wheel.w.mountingHoles;`
// （Connections Example.sysml）のように、各エンドポイントの前に多重度
// を置くこともある（従来2項形にはエンドポイント側の多重度ラベルが
// 無かった。2026-08-29、
// add_connectionendmember_leading_multiplicity対応中に連鎖的に発見）。
connectUsage
    : variability='variant'? prefixMetadataAnnotation* 'connect'
      ( fromMult=multiplicitySpec? fromEnd=connectorEndPath 'to' toMult=multiplicitySpec? toEnd=connectorEndPath
      | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
      )
      ( partBody | ';' )
    ;

// `connection :MatesWith connect [1] be to [1] be;`（ShapeItems.sysml、
// 20件超）・`connection :HappensDuring connect sourceEvent to [1]
// source;`（Flows.sysml）のように、`connectUsage`（キーワード無し型）とは
// 別に、`connection`キーワード+型節+connectorEnd側multiplicityを伴う形が
// ある。
// `abstract connection connections: Connection[0..*] nonunique :>
// linkObjects, parts { ... }`（Connections.sysml/
// CausationConnections.sysml）のように、`connect`を伴わない裸の
// `connection`usage形（itemUsage/partUsage等と同型）も第2の代替として
// 持つ。既存の`connect`形とは語順が異なる（`connection`の直後が`:`
// `typeRef`か`simpleName`かでANTLRの通常の先読みにより曖昧性なく解決
// される）。
// `#derivation connection { ... }`（Drone_BaseArchitecture.sysml）のような
// `#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
// `#multicausation connection : MultiCauseEffect connect ( cause1 ::>
// causer1, cause2 ::> causer2, ... );`（CauseAndEffectExample.sysml）の
// ように、型付き`connect`節にも括弧で囲んだn元end列（connectUsageと
// 同じ設計）が付きうる（2026-08-28、730件回帰チェックで発見）。
connectionUsage
    : prefixMetadataAnnotation* 'connection' ':' typeRef=namespacePath 'connect'
      ( firstMult=multiplicitySpec? firstEnd=connectorEnd
        'to' thenMult=multiplicitySpec? thenEnd=connectorEnd
      | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
      )
      ( partBody | ';' )
    // `abstract connection capabilityToGoals[*] : CapabilityToGoalDerivation;`
    // （CoSMAPackage.sysml）のように、名前の直後に多重度、その後に型節と
    // いう順序もある（partUsage/requirementUsageと同じpreMult/postMult
    // 設計。2026-08-28、730件パース失敗の要因分析で発見）。
    // `variant connection adoption_certificate_TypeB1 : Adoption_Certificate
    // connect (parent1 ::> woman, ...);`（family.sysml、variation part本体
    // 内）のように、Variability機能の先頭修飾子がここにも付く（partDef/
    // attributeUsageと同じ理由。2026-08-29、
    // add_connectionusage_variant_prefix対応中に発見）。
    // `connection de : DE, BC connect b to c;`（ConnectionUsage_Invalid.sysml）
    // のように、名前付き代替の型節がカンマ区切りの複数型を取ることが
    // ある（従来単一IDのみだった。第1代替の`typeRef`とは別のラベル
    // （`namedTypeRef`）を使う（`ctx.typeRef is not None`が代替の判別に
    // 使われているため、同じラベルを再利用すると判別が壊れる）。2026-09、
    // 参照実装比較レポートで発見）。
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'connection' simpleName?
      // `connection link : DataLink connect tx.txPort to rx.rxPort;`
      // （dfa-coverage-advanced.sysml）のように、名前と型節の両方を持つ
      // connectionUsageにもインライン（本体`{}`なし）の`connect...to...`が
      // 続きうる（interfaceUsageの第2代替と同型の拡張。2026-08-29、235件
      // パース失敗の要因分析で発見）。
      featureTail
      ( 'connect'
        ( firstMult=multiplicitySpec? firstEnd=connectorEnd
          'to' thenMult=multiplicitySpec? thenEnd=connectorEnd
        | '(' naryEnds+=connectorEndPath (',' naryEnds+=connectorEndPath)+ ')'
        )
      )?
      ( partBody | ';' )
    ;

// ConnectorEnd の `(declaredName=Name ReferencesKeyword)? OwnedReferenceSubsetting` を
// 反映。名前付き end (`end1 references a`) と素の参照 (`a`) の両方を許可する。
// `connect payload ::> emitter to mount ::> mount`（名前の付いた端を `::>` でも書ける）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
connectorEnd
    : (ID ('references' | '::>'))? qualifiedName
    ;

// `connectorEnd`と同型だが、`connectUsage`専用に`.`/`::`両対応の
// `namespacePath`を使う（`connectorEnd`自体は他の共有箇所の既存出力に
// 影響するため変更しない）。
// `cause1 ::> causer1`（CauseAndEffectExample.sysml）のように、`::>`は
// `references`キーワードの記号形の同義語（KerMLのReferences定義）。
// 2026-08-28、n元connect文の調査で発見。
connectorEndPath
    : (ID ('references' | '::>'))? namespacePath
    ;

// 各セグメントはIDまたはQUOTED_NAME（例: `'Boil Water'.w`）。単一引用符名は
// 宣言位置だけでなく参照位置でも使われる（`'Boil Water' then join1;`）ため、
// qualifiedNameを再利用する全ての規則（connect/flow/transition/message/
// dependency等）で参照位置での単一引用符名がサポートされる。
// `first Q::x then b;`・`do Q::x;`・`connection c connect a to Q::x;`（パッケージを付けた名前。2026-12-27）
qualifiedName
    : (ID | QUOTED_NAME) (('.' | '::') (ID | QUOTED_NAME))*
    ;

// 式の中の名前。`::` を含むものは namespacePathRefExpr になる
dottedName
    : (ID | QUOTED_NAME) ('.' (ID | QUOTED_NAME))*
    ;

// --- フェーズ2: flow (8.2.2.13) ---------------------------------------------
// 参照: KerML.xtext の `fragment FlowDeclaration`。
// `'of' PayloadFeatureMember` と `'from' FlowEndMember 'to' FlowEndMember` は
// どちらも独立してoptionalだが、ここでは`flow of T from a to b;` 形を
// 最小サポートする。
// `abstract flow flows: Flow[0..*] nonunique :> messages, flowTransfers
// { doc ... }`（Flows.sysml、2件）のように、`of`/`from...to`を伴わない
// 裸のflow usage形（connection/allocation/message等と同型）も第2代替
// として持つ（connectionUsageのbare形と同じ設計）。
// `flow '外界の映像を撮る'.'映像' to '前方障害物との距離を推定する'.
// 'カメラ映像';`（adas-sysmlv2-main、実モデル）のように、`from`キーワード
// を省略した2端点直接形（`actionFlowStmt`のflowShort相当）が、action本体の
// 外（part/package直下）でも使われる。公式Xtext文法（org.omg.
// sysml.xtextの`FlowDeclaration`fragment）の`ownedRelationship +=
// FlowEndMember 'to' ownedRelationship += FlowEndMember`という代替に
// 対応する。
// `flow '前方衝突警報を通知する'::'前方衝突を警告する'.'警告音' to ...;`
// （adas-sysmlv2-main、実モデル、12件）のように、端点が`::`と`.`を
// 混在させる場合もあるため、`qualifiedName`ではなく`namespacePath`を
// 使う。
// `flow publish_request from producerBehavior.publish.request to
// publicationPort.publish { attribute :>> isInstant = true; }`
// （ServerSequenceOutsideRealization-3.sysml）のように、裸短縮形
// （`from...to`）に名前を伴い、かつ`;`終端の代わりに本体を持つことも
// ある（従来この代替に名前スロット自体が無かった。2026-08-29、235件
// パース失敗の要因分析で発見）。
// `ofType`/`typeRef`という専用ラベルを使うことで、両代替の無ラベル`ID`が
// 合算されるANTLRの既知の挙動を避け、`ctx.typeRef`の有無で代替を判別
// できるようにする（interfaceUsageのtypeRefと同じ設計。2026-08-29、
// 名前スロット追加に伴いsimpleNameの有無だけでは判別できなくなった
// ため対応）。
// `flow :>> publish_message: Transfers::MessageTransfer { ... }`・
// `flow :>> publish_message from producer... to server... { ... }`
// （ServerSequenceOutsideRealization-2/3.sysml、ServerSequenceRealization-
// 2/3.sysml）のように、名前省略代替（両代替とも）は`postKind`（型節後
// のredefine）しか持たなかったが、名前の代わりに`preKind`（型節前に
// redefineターゲットを置く形、attributeUsage等と同型）も取りうる
// （2026-08-29、add_flow_end_member_triple_colon_gt_operator対応中に
// 連鎖的に発見）。
// `flow call_getItems of CallGiveItems[1] from tlu.cll to apsph.cll;`
// （AHFSequences.sysml）のように、`of`型の直後に多重度`[1]`が付くことも
// ある。`ofMult`という専用ラベルを使う必要がある。無ラベルの
// `multiplicitySpec`のままだと個数はリストにならない（`?`なので単一
// 参照のまま）が、`getTypedRuleContext`は代替（ラベル）を区別せず型
// だけで子ノードを検索するため、第2代替側の無ラベル`ctx.
// multiplicitySpec()`が誤って第1代替の`ofMult`ノードを拾ってしまう
// （両代替は同じFlowUsageContextを共有するため）。この衝突を避ける
// ため、第2代替側の多重度にも`typeMult`という専用ラベルを付ける
// （`ofType`/`typeRef`と同じ設計思想だが、今回は`getTypedRuleContext`
// の型ベース検索という別の衝突パターン。2026-08-29、
// add_interfaceusage_nary_connect_form対応中に連鎖的に発見）。
// `flow of fuel : Fuel from pump.fuelOutPort.fuel to
// vehicle.fuelInPort.fuel;`（3d-Function-based Behavior-item.sysml）の
// ように、`of`節が「型のみ」ではなく「名前:型」のnamed payload形を
// 取ることもあり、かつこの規則自身の名前（flowの名前）は省略され
// うる。`ofName`という専用ラベルに加え、この規則自身の名前にも
// `flowName`という専用ラベルを与える（無ラベルの位置参照だと、
// 名前省略時に`ofName`側を誤って拾ってしまうため。messageUsageの
// `messageName`/`payloadName`と同型。2026-08-29、730件ベースライン
// 154件エラー要因分析で発見）。
flowUsage
    : 'flow' flowName=simpleName?
      (preKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') preTarget+=namespacePathList)*
      ( 'of' (ofName=simpleName ':')? ofType=ID ofMult=multiplicitySpec? )?
      ( 'from' fromEnd=namespacePath 'to' toEnd=namespacePath
      | fromEnd=namespacePath 'to' toEnd=namespacePath
      )?
      ( partBody | ';' )
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'flow' flowName=simpleName?
      // `abstract flow controlActions [*] : ControlAction;`（多重度が型節の前）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
      // `flow :>> publish_message: Transfers::MessageTransfer { ... }`の
      // ように、型節が`::`修飾名を取ることもあるため`ID`単体ではなく
      // `namespacePath`を使う（同じ行の反例のため、preKind対応と同時に
      // 発見・対応）。
      // `flow : FuelFlow of Fuel from tankAssy... to eng...;`
      // （Flow Definition Example.sysml）・`flow fuelTransfer : FuelFlow
      // from system.a.outPort to system.b.inPort;`（comprehensive_data_loss.sysml）
      // のように、型節を持つこの代替も第1代替と同じ`of`ペイロード型節・
      // `from...to`端点節を併用できる（2026-09、参照実装比較レポートで
      // 発見）。
      featureTail
      ( 'of' (ofName=simpleName ':')? ofType=ID ofMult=multiplicitySpec? )?
      ( 'from' fromEnd=namespacePath 'to' toEnd=namespacePath
      | fromEnd=namespacePath 'to' toEnd=namespacePath
      )?
      (endKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') endTarget+=namespacePathList)*
      ( partBody | ';' )
    ;

// `abstract flow def MessageAction :> Action, Link { ... }`（Flows.sysml、
// 4件）のように、`flow def`という定義形は他の`*Def`規則（partDef等）と
// 同型（`abstract`修飾子・継承節・body）である。
flowDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'flow' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// --- フェーズ2: action の item パラメータ (8.2.2.17) ------------------------
// 参照: SysML.xtext の `ItemUsage`（`ItemUsageKeyword: 'item'`）と
// `FeatureDirection`（'in' | 'out' | 'inout'）。
// `individual action def AP1 { ... }`（IndividualTest.sysml）のように、
// `individual`はaction defのプレフィックス修飾子としても使われる
// （2026-08-28、参照実装比較レポートP0-3で発見。occurrenceDef参照）。
// `variation action def A { variant action a1; variant action a2; }`
// （VariabilityTest.sysml）のように、Variability機能の先頭修飾子がここにも
// 付く（partDefと同じ理由、2026-08-28）。
actionDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'action' 'def' simpleName? inheritanceClause? ( actionBody | ';' )
    ;

actionBody
    : '{' actionBodyElement* '}'
    ;

useCaseBody
    : '{' actionBodyElement* resultExpressionMember? '}'
    ;

// `abstract calc getNextState: GetNextState;`（StateSpaceRepresentation.
// sysml、action def本体直下のbareなcalc usage）のように、`calculationUsage`
// 等のusage-keyword規則もaction def本体内で使える必要があるため、
// `calcBodyElement`と同型に`partBodyElement`への委譲を末尾（フォール
// バック）として持つ。action def本体専用の要素（decision/fork等の制御
// ノード・代入文・send/accept/perform/message/if文・action flow文）は
// 先に列挙する（message は messageUsage で受ける。`flow from a to b;`が`partBodyElement`の`flowUsage`と
// `actionFlowStmt`の両方で受理可能な曖昧性を持つため、`actionFlowStmt`を
// 先に置いて既存の`flow_stmt`出力を優先させる必要がある）。
actionBodyElement
    : flowControlNode
    | terminateActionStmt
    | assignmentStmt
    | sendActionStmt
    | acceptActionStmt
    | performActionStmt
    | ifActionStmt
    // 波括弧必須のifActionStmtとは別の、ガード付きsuccession短縮形。
    | guardedTargetSuccessionStmt
    | defaultTargetSuccessionStmt
    | actionFlowStmt
    // `then while i > 0 { ... }`・`loop { ... } until b;`
    // （StructuredControlTest.sysml）のように、`action`キーワード・名前を
    // 一切伴わない匿名のwhile/loopアクションがある（named action usage
    // の`while`ガード・`until`節とは別の、より単純な短縮形。2026-08-29、
    // 730件ベースラインの154件エラー要因分析で発見）。
    | loopActionStmt
    // `for n : ScalarValues::Integer in (1, 2, 3) { ... }`
    // （StructuredControlTest.sysml）・`for vehiclePower in powerProfile
    // { ... }`（Assignment Example.sysml、型節省略）のように、for-loop
    // アクションがある（従来は完全に未実装だった。2026-08-29、
    // 730件ベースラインの154件エラー要因分析で発見）。
    | forLoopActionStmt
    | partBodyElement
    ;

forLoopActionStmt
    : isThen='then'? 'for' loopVar=simpleName (':' typeRef=namespacePath)? 'in' iterable=expression
      ( actionBody | bodyAction )
    ;

loopActionStmt
    : isThen='then'? ( 'while' guard=expression ( actionBody | bodyAction ) | 'loop' actionBody )
      ( 'until' untilGuard=expression ';' )?
    ;

// 公式コーパスには`in attribute domainValues [0..*];`・`in ref
// alternative : Anything { doc ... }`・`in calc :>> eval =
// evaluationFunction;`のように、`item`以外の型キーワード（`attribute`/
// `ref`/`calc`/`action`）・`::`修飾型・多重度・redefine節・値代入・body
// を組み合わせた形が広く使われている（6ファイル・14件超）。他のusage
// 規則と同じ設計（名前省略・pre/post redefine節）を使う。型節は`::`修飾名
// も取れるよう`ID`ではなく`namespacePath`を使う。
// `actionBodyElement`（action def本体）だけでなく、`in ref :>>
// alternatives = studyAlternatives;`のように`objective`/`subject` usage
// 本体（partBodyElementベース）にネストして使われる例（TradeStudies.sysml）
// もあるため、`partBodyElement`の代替にも登録する（calc def本体は
// `calcBodyElement`が`partBodyElement`に委譲するため、この登録だけで
// StateSpaceRepresentation.sysml/SampledFunctions.sysml/VerificationCases.
// sysmlのcalc def内の同型パラメータも合わせて解決する）。
// `in calc calculation { in x; }`（SampledFunctions.sysml）のように、
// calc種別のactionParameter自身のbody内部にさらにactionParameter
// （`in x;`）をネストする形もあるため、actionParameter自体を再帰的に
// body内へ登録する（documentationStmt/bareDocCommentに加えて）。
// `in transitionLinkSource [1]: StateAction :>> ...;`（States.sysml）の
// ように、多重度を型節より先に置く逆順（eventOccurrenceUsageStmtと同型の
// 順序）もある。既存の「型節→多重度」という通常順（他の多数の実例）は
// 維持しつつ、`preMult`/`postMult`という別ラベルで両方の位置に多重度を
// 許すことで両順序を曖昧性なく共存させる。
// `in clock : Clock[1] default enclosingItem.localClock;`
// （SpatialItems.sysml/Time.sysml）・`in target : Occurrence[1] default
// that as Occurrence { doc ... }`（Actions.sysml）のように、
// actionParameterはattributeUsage/itemUsage等と同型の排他選択
// （`default expr`｜`= expr`）を持つ。
// `out xxx : ~xxxx;`のように、portUsageと同じ`~`接頭辞（共役ポート
// 参照）を型節が取りうる（actionのin/outパラメータとしてport型を渡す形）。
// `in part testVehicle : Vehicle = VehicleMassTest::testVehicle;`
// （Verification Case Definition Example.sysml）のように、kind節に
// `part`も現れる（従来item/attribute/ref/calc/actionのみで`part`が
// 抜けていた。2026-08-29、235件パース失敗の要因分析で発見）。
// `private in ref y: A, B;`（ItemTest.sysml）のように、visibilityIndicator
// が方向修飾子の前に付くことがある（従来actionParameterには一切登録
// されていなかった。featureUsage側にdirectionを追加する案は、
// featureUsageがpartBodyElement/stateBodyElement等でactionParameterより
// 先に登録されているため`in x : Type;`のような裸形の判別が曖昧になり
// 既存の多数のテストを壊した。actionParameter自体は`direction`が
// 必須のため、こちらにvisibilityIndicator?を足す方が安全。2026-08-29、
// 235件パース失敗の要因分析で発見）。
actionParameter
    : visibilityIndicator? (direction | dirReturn='return')
      // `private in ref item y: A, B;`（ItemTest.sysml(xpect)）のように、
      // `ref`と種別キーワード（`item`等）が複合で現れることがある
      // （従来`kind`は単一トークンのみで、`ref`単独か`item`等単独かの
      // いずれかしか受理できなかった）。`isRef`を独立したラベルに分離
      // することで、`ref`単独・`item`等単独・`ref item`複合のいずれも
      // 受理する（2026-08-29、add_actionparameter_compound_kind対応中に
      // 発見）。
      // `in individual :>> testVehicle : TestVehicle1 { ... }`
      // （Verification Case Usage Example.sysml）のように、'occurrence'
      // キーワードを省略した暗黙occurrence usage形（occurrenceUsageと
      // 同じ`isIndividual`先頭修飾子）を持ちうる（2026-09、参照実装比較
      // レポートで発見）。
      // `in port materialIn : ~MaterialPortDef;`（Fischertechnik.sysml）
      // のように、direction付きポート宣言のkindに'port'が含まれていな
      // かった（2026-09、参照実装比較レポートで発見）。
      // `in concern c : C;`・`out requirement r : R;`・`out verification v[*];`・`out use case u[*] : U;`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
      isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'?
      isRef='ref'?
      isIndividual='individual'?
      portion=('snapshot' | 'timeslice')?
      prefixMetadataAnnotation*
      ( kindLead=('perform' | 'exhibit' | 'assert' | 'event')? kind=('item' | 'attribute' | 'part' | 'calc' | 'action' | 'port' | 'concern' | 'requirement' | 'verification' | 'occurrence' | 'state' | 'constraint' | 'case' | 'analysis' | 'view' | 'viewpoint' | 'rendering' | 'connection' | 'interface' | 'allocation' | 'flow' | 'message' | 'enum')
      | kindLead='include'? kindUse='use' 'case' )?
      simpleName?
      // `private in ref y: A, B;`（ItemTest.sysml）のように、型節が
      // カンマ区切りの複数型を取ることがある（caseUsage等と同じ
      // extraTypeRefsパターン。2026-08-29、235件パース失敗の要因分析で
      // 発見）。
      // `in whileTest default {true} { doc ... }`（Actions.sysml、2件）
      // のように、`default`値が波括弧で囲まれた式（`{true}`）を取ることが
      // ある。直後のactionParameter自体のbody（同じく`{...}`）とは別物で、
      // resultExpressionMemberと同型（末尾`;`は省略可能）に扱う。
      // `out attribute positions :> ISQ::length[*] := ( );`
      // （Assignment Example.sysml）のように、`=`とは別に`:=`という
      // 代入演算子も使われる（2026-08-28、730件パース失敗の要因分析で
      // 発見）。
      featureTail
      ( 'default' ('=' | ':=')? ( '{' braceDefault=expression ';'? '}' ) )?
      // `in dt : TimeValue { @ToolVariable { name = "deltaT"; } }`
      // （AnalysisAnnotation.sysml）のように、型節直後のbodyに
      // `@Type { ... }`ショートハンド形のインラインメタデータ注釈が
      // 続くことがある（2026-08-28、730件パース失敗の要因分析で発見）。
      // `private in ref y: A, B { part B_b redefines B::b; port B_x
      // redefines B::x; }`（PartTest.sysml、port def本体内）のように、
      // bodyに一般のpartBodyElement内容（part/port等のredefine宣言）が
      // 続くこともある（従来はdocumentationStmt/bareDocComment/
      // actionParameter/metadataUsageの4種のみに限定されていた。
      // partBodyElement自体がこの4種を全て含むため、他の多くの規則と
      // 同じ`partBodyElement*`に揃えることで一般化する。この変更は
      // actionParameter自体がどのルールへディスパッチされるかには
      // 影響しない（同ルールのbody内容の許可範囲を広げるのみ）ため、
      // feedback_grammar_alt_order_ambiguityで警告された代替順
      // アンビギュイティのリスクはない。2026-08-29、
      // add_nested_packagedef_in_partbody対応中に連鎖的に発見）。
      ( memberBody | ';' )
    ;

direction
    : 'in' | 'out' | 'inout'
    ;

// --- decide/fork/join/merge の制御フローノード (8.2.2.17) ------------------
// 参照: KerML.xtext の `DecisionNode`/`ForkNode`/`JoinNode`/`MergeNode`
// （'decide'|'fork'|'join'|'merge' + 宣言名(省略可) + body-or-semi）。
// 公式仕様通りに名前をAST化する。bodyはactionBodyElementの反復を許可する
// （ネストしたcontrol nodeや代入・send actionを書けるようにする）。
// キーワードは公式文法（sysml2-cli/grammar/sysml.peg の`KW_DECIDE`、
// SysML-textual-bnf.kebnf の`'decide'`）に合わせて`decision`ではなく
// `decide`が正しい（2026-08-28、`then decide`未対応の調査中に発見した
// 既存の誤り。実コーパスでも`decide;`/`then decide D;`という形でのみ
// 使われ、`decision`が実際のキーワードとして使われている例は無い）。
// `action A1; then fork F { ... }`（ControlNodeTest.sysml）・
// `then merge m;`（ActionTest.sysml）・`then decide D;`（DecisionTest.sysml.xt）
// のように、succession先としてcontrol nodeをインライン宣言する形が
// 広く使われるため、assignmentStmtと同じ`isThen`先頭修飾子を追加する
// （2026-08-28、730件パース失敗の要因分析で発見。コーパス全体で11件の
// パース失敗の直接原因）。
// `#Security fork;`（Metadata_valid.sysml(xpect)）のように、`#Type`前置
// メタデータ注釈を持つこともある（2026-08-29、
// add_actionusagestmt_flowcontrolnode_prefix_metadata対応中に発見）。
flowControlNode
    : prefixMetadataAnnotation* isThen='then'? kind=('decide' | 'fork' | 'join' | 'merge') simpleName? allocationTail ( actionBody | ';' )
    ;

// --- terminate action (Section 7.17 TerminateActionUsage) --------------------
// 参照: KerML.xtext/SysML-textual-bnf.kebnf の`TerminateActionUsage`
// （'terminate' <target>? ';'）。`then terminate;`（ActionTest.sysml）の
// ように、succession先としてインライン宣言する形は他のcontrol node
// （flowControlNode）と同じ`isThen`先頭修飾子を持つ。`terminate
// processor.workflowProcess;`（Terminate Actions Example-2.sysml）のように、
// 対象は`.`/`::`区切りの参照式（namespacePath）。`action stop terminate;`
// （Terminate Actions Example-1.sysml）のように、named action usage自体の
// 本体（波括弧無し）としても使われるため、actionUsageStmtのbody節にも
// 登録する（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
terminateActionStmt
    : isThen='then'? 'terminate' target=namespacePath? ( actionBody | ';' )
    ;

// --- 代入文 (Section 7.17 AssignmentActionUsage) -----------------------------
// 両演算子（`=`/`:=`）を正しく認識し、name/operator/valueを埋める。
// 先頭の`'assign'`キーワードは省略可能（SysML.xtextのAssignmentActionUsageは
// 明示的な`assign`キーワード形と、KerMLの暗黙のFeatureWrite（キーワード無し）
// 形の両方を許す）。
// `private action initialization\n    assign index := 1;`
// （Actions.sysml、LoopActionのfor-loop展開）のように、代入文自体に
// `action`キーワード+名前という名前付きノード形（公式のAssignmentNode
// DeclarationがActionNodeUsageDeclarationとして許す、`action`キーワード+
// 名前の省略可能プレフィックス）と、直前ノードとの暗黙の連鎖を表す先頭の
// 裸`then`（公式のEmptySuccessionMember、対象参照を伴わない`then`単体）も
// 持つ。visibility修飾子（`private`）も同時に必要。連鎖の意味解釈は
// linter.py側の仕事であり本パーサーの範囲外（bareThenStmt/bareFirstStmtと
// 同じ方針）。代入先は`do assign counter.count := counter.count + 1;`
// （AssignmentTest.sysml）のようにドット区切りのfeature chainを取りうる
// ため、simpleNameではなくnamespacePathを使う（2026-08-28、参照実装比較
// レポートP0-1/P0-5で発見）。
assignmentStmt
    : isThen='then'? visibilityIndicator? (isAction='action' ('<' shortName=(ID | QUOTED_NAME) '>')? actionName=simpleName? nodeSpecialization?)? isAssign='assign'? target=namespacePath op=('=' | ':=') value=expression ( actionBody | ';' )
    ;

// --- send action (Section 7.17 SendActionUsage) ------------------------------
// 公式文法の SendNode と同じく、送るもの・`via`・`to` はどれも省ける（`send;` も可）。両方書くときは
// `via`、`to` の順（逆は構文エラー。参照実装で確認、2026-12-25）。先頭に裸の`then`（直前ノードとの
// 暗黙の連鎖）を持ちうる。
//   send FCW::'FCWの作動を判定する'.'警報' via '警報出力';       （adas-sysmlv2-main）
//   action publish send new Publish(someTopic, somePublication) via publicationPort;
//   action turnVehicleOn send ignitionCmd via driver.p1 { in ignitionCmd : IgnitionCmd; }
//   action snd send { in :>> payload = s; }      （ActionTest.sysml。送るものを本体で決める）
//   action snd2 send via this to aa.target;      （ActionTest.sysml）
//   then send new Show(shoot.picture) to screen;
// `payload=namespacePath` を `expression` へ置き換えると、文字列の `payload` に依存する呼び出し元が
// 壊れるため、`new` 式と文字列などのリテラルは別のラベルで受ける。
sendActionStmt
    : isThen='then'? 'action' ('<' shortName=(ID | QUOTED_NAME) '>')? name=simpleName nodeSpecialization? 'send' sendPayload? ( 'via' via=namespacePath )? ( 'to' to=namespacePath )?
      ( actionBody | ';' )                                          # sendActionNamed
    | isThen='then'? ('action' nodeSpecialization?)? 'send' sendPayload? ( 'via' via=namespacePath )? ( 'to' to=namespacePath )?
      ( actionBody | ';' )                                          # sendActionAnonymous
    ;

sendPayload
    : payload=namespacePath
    | payloadLiteral=literal
    | 'new' newPayloadType=namespacePath '(' (newPayloadArgs+=newArgument (',' newPayloadArgs+=newArgument)*)? ')'
    | payloadExpression=expression   // `send f(x);`
    ;

// `action s : Act send ...` の型・特化・多重度と、accept が受け取るものの `: Sig`・`:> f`・`[1]`（公式文法の
// UsageDeclaration・PayloadFeatureSpecializationPart。順序は問わない。参照実装で確認、2026-12-26）
nodeSpecialization
    : ( (':' | 'defined' 'by') types+=namespacePath (',' types+=namespacePath)*
      | mult+=multiplicitySpec
      | kind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') target+=namespacePathList
      )+
    ;

// accept が受け取るもの。名前だけなら型（`accept Sig`）、`:`・`:>`・`=` などが続けば名前。名前は省ける
// （`accept : Sig`・`accept :>> sg`。参照実装で確認、2026-12-26）
acceptPayload
    : ('<' shortName=(ID | QUOTED_NAME) '>')? message=namespacePath nodeSpecialization? payloadValue?
    | ('<' shortName=(ID | QUOTED_NAME) '>')? nodeSpecialization payloadValue?
    | payloadValue
    | leadingMult=multiplicitySpec message=namespacePath                              // `accept [1] Sig`
    ;

payloadValue
    : ( 'default' ('=' | ':=')? | '=' | ':=' ) value=expression
    ;

// entry・do・exit と遷移の `do` に直接書く send・accept（`do action q send x via p { ... }`）。送るものは
// アクションの中の send と違って省けない。式も書ける
inlineSendOrAccept
    : ( hasAction='action' ('<' shortName=(ID | QUOTED_NAME) '>')? name=simpleName? nodeSpecialization? )?
      ( 'send' payload=expression ( 'via' sendVia=namespacePath )? ( 'to' sendTarget=namespacePath )?
      | 'accept' acceptParameter
      )
    ;

// accept の受け取るもの・時間や条件・ポート（acceptActionStmt の説明を参照）
acceptParameter
    : acceptPayload ( 'after' afterDuration=expression | triggerKind=('at' | 'when') triggerExpr=expression )?
      ( 'via' port=namespacePath )?
    | triggerKind=('at' | 'when' | 'after') triggerExpr=expression ( 'via' port=namespacePath )?
    ;

// --- accept action (Section 7.17 AcceptActionUsage) --------------------------
// 型指定ありの形（`accept msg : T via port;`）と型指定なしの形
// （`accept msg via port;`）の両方に対応する。
// `action '外界取得' accept scene : Items::'外界' via 'レンズ';`
// （adas-sysmlv2-main、実モデル、15件）のように、ネストしたアクション
// ノードに`action`キーワード+名前という名前付きプレフィックスを伴い、
// 本体自体が波括弧なしの単一`accept ...;`文である形も持つ（assign/while
// と同型のパターン）。公式Xtext文法の`AcceptNodeDeclaration`
// fragment（`ActionNodeUsageDeclaration?`= `ActionUsageKeyword
// UsageDeclaration?`の省略可能プレフィックス）に対応する。
// messageType節（`Items::'外界'`・`Parts::'方向指示器'::'指示状態'`という
// 3階層`::`区切りも実在）は`::`区切り型参照を受理できるよう
// `namespacePath`を使う。
// `then accept sig after 10[SI::s];`（ActionTest.sysml）のように、
// `via`節が無く代わりに`after`継続時間（タイムアウト）節を持つ形もある
// （従来`via`節は必須だったが、`then accept S;`という`via`/`after`いずれも
// 無い裸形も同じくActionTest.sysmlで使われているため、この節全体を
// 任意化する。2026-08-29、235件パース失敗の要因分析で発見）。
// `accept cl:CallGiveItems via tellu.APIS_HTTP do action { first start;
// ... }`（AHFNorwayTopics.sysml）のように、`;`終端の代わりに`do action
// { actionBodyElement* }`という明示的な振る舞い節を持つこともある
// （entryActionMember/doActionMemberのbody形と同じ設計。2026-08-29、
// add_ahfnorwaytopics_composite_gaps対応中に発見）。
// `action engineStarted accept engineStart: EngineStart { ... }`
// （3a-Function-based Behavior-1.sysml）のように、`;`終端の代わりに
// `do`/`action`キーワード無しの裸の`{ actionBodyElement* }`本体を直接
// 持つこともある（2026-08-29、add_acceptactionstmt_named_body対応中に
// 発見）。
// `then accept at new Time::Iso8601DateTime(...);`・`then accept when
// b.f;`（ActionTest.sysml）のように、`transitionTrigger`にすでにある
// `at`/`when`トリガー節（式ベースの時刻/変化トリガー）を、acceptアクション
// 自身のトリガーとして直接持つこともある（従来の`message=qualifiedName`
// 単純参照形とは別代替。2026-08-29、add_acceptactionstmt_trigger_clause
// 対応中に発見）。`accept after 5 [SI::s];`（継続時間トリガー）と、
// これらの後ろの`via`節も同じ（参照実装で確認。2026-12-25）。
acceptActionStmt
    : isThen='then'? visibilityIndicator? ('action' ('<' shortName=(ID | QUOTED_NAME) '>')? actionName=simpleName? nodeSpecialization?)?
      // 受け取るものの型もポートも `Pkg::Sig`・`Ctl::p` のように修飾名で書ける（参照実装で確認、2026-12-25）
      'accept' acceptParameter
      ( ';' | hasDoAction='do' 'action' actionBody | hasBareBody=actionBody )
    ;

// --- perform action (Section 7.17 PerformActionUsage) -------------------------
// `then perform body;`（Actions.sysml、LoopActionのfor-loop展開）の
// ように、直前ノードとの暗黙の連鎖を表す先頭の裸`then`を持つ
// （assignmentStmtと同じ考え方）。
// `perform action '外界の映像を出力する' { ... }`・`perform action
// 'LDWをONにする' redefines 'スイッチをONにする' { ... }`
// （adas-sysmlv2-main、実モデル、19件）のように、`action`キーワード+
// 名前(+任意でredefines節)+波括弧bodyを伴うperformアクションも持つ。
// 公式Xtext文法の`PerformActionUsageDeclaration`fragment
// （`ActionUsageKeyword UsageDeclaration?`、UsageDeclarationはredefines
// 等のFeatureSpecializationを含む）に対応する。actionUsageStmtと同型の
// 名前プレフィックス・redefine節・bodyを持つ。
// `perform FCW::'外界の映像を撮る';`（adas-sysmlv2-main、実モデル、
// 11件）のように、裸参照対象が`::`区切り（他パッケージ参照）を伴う
// 場合もあるため（dependencyStmtと同じ考え方）、`namespacePath`を使う。
performActionStmt
    // `perform GroundSupportSystem::performCrewIngress :>> performCrewIngress;`
    // （Apollo11MissionExecutionPackage.sysml）のように、`action`キーワード
    // を伴わない裸形にもredefine節を持ちうる（2026-08-28、730件回帰
    // チェックで発見。fix_portionusage_redefine_clause対応中に同ファイルで
    // 連鎖的に見つかった別のギャップ）。
    // `variation perform action doXorY { variant perform doX; variant
    // perform doY; }`（7a1-Variant Configuration...-a.sysml）のように、
    // Variability機能の先頭修飾子がここにも付く（2026-08-28、730件パース
    // 失敗の要因分析で発見）。
    // `perform illuminateRegion.sendOnOffCmd { out onOffCmd =
    // onOffCmdPort.onOffCmd; }`（Flashlight Example.sysml）のように、
    // 裸参照形にも`action`キーワード付き形と同型のbodyが続くことがある
    // （2026-08-28、730件パース失敗の要因分析で発見）。
    // `perform action2:>> action2 = ActionTree::action0.action2;`
    // （VehicleModel_2_Simplified.sysml）のように、この裸参照形（`action`
    // キーワード無し）にも、`action`キーワード付き形と同様にredefine節の
    // 後に`= value`値代入が続くことがある（従来この代替にだけ移植されて
    // いなかった。2026-08-29、add_requireusage_feature_chain_target対応中
    // に連鎖的に発見）。
    // `perform deliver : Deliver;`（`action` 無しで型を書く LLM の書き方）。参照実装は受け付け、
    // deliver を参照として解決する（2026-10-16、perform_drop_action の変異体）
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'perform' namespacePath bareMult=multiplicitySpec? ((':' | 'defined' 'by') conjugated='~'? bareTypeRef=namespacePath)?
      ( postKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList
      // `perform action :>> generateThrust[1];`・`perform action redefines g : T, U;`（3 つ目の held-out、ode4hera。
      // KerML の FeatureSpecializationPart は特化・型付け・多重度をどの順にも書ける。2026-11-05）
      | ':' postTypes+=namespacePath (',' postTypes+=namespacePath)*
      | postMult=multiplicitySpec
      )*
      ( 'default' ('=' | ':=')? defaultValue=expression | ('=' | ':=') value=expression )?
      ( actionBody | ';' )
    // `perform action performLunarMission : PerformLunarMission;`
    // （MissionPackage.sysml）のように、`action`キーワード付き形にも型節が
    // 付くことがある（2026-08-28、730件パース失敗の要因分析で発見）。
    // `hasActionKeyword`という専用ラベルを`action`トークンに付ける
    // （typeRefの追加により、無ラベルの`ctx.namespacePath()`が両代替の
    // occurrenceを合算したリストを返すようになり、第1代替（裸参照）との
    // 判別に使えなくなったため。トランスフォーマー側はこのラベルの有無で
    // 代替を判別する）。
    // `perform action takePicture[*] :> PictureTaking::takePicture;`
    // （camera.sysml）のように、`action`キーワード付き形にも名前直後の
    // 多重度`[...]`が付くことがある（2026-08-29、235件パース失敗の要因
    // 分析で発見）。
    | isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'perform' hasActionKeyword='action' actionName=simpleName?
      mult=multiplicitySpec?
      ((':' | 'defined' 'by') conjugated='~'? typeRef=namespacePath)?
      // `perform action takePhoto[*] ordered references takePicture;`
      // （Action Performance Example.sysml）のように、postKindが`::>`の
      // 記号同義語である'references'キーワード自体を欠いていた
      // （2026-09、参照実装比較レポートで発見）。
      // `perform action ucPlan ::> planDelivery;`（SYSMOD の use case、sysmod-sysmlv2）
      // のように、記号形の`::>`も同じ位置に書ける（'references'だけ受け付けて
      // いた。2026-10-15、Pilot との差分評価（eval/pilot_parity）で発見）。
      ( postKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList
      // `perform action :>> generateThrust[1];`・`perform action redefines g : T, U;`（3 つ目の held-out、ode4hera。
      // KerML の FeatureSpecializationPart は特化・型付け・多重度をどの順にも書ける。2026-11-05）
      | ':' postTypes+=namespacePath (',' postTypes+=namespacePath)*
      | postMult=multiplicitySpec
      )*
      // `perform action :>> doXorY = doX;`（7a1-Variant Configuration...-a.sysml）
      // のように、attributeUsageと同様、redefine節の後に`= value`で値代入
      // できる（従来performActionStmtには移植されていなかった。2026-08-29、
      // 730件ベースライン154件エラー要因分析で発見）。
      ( 'default' ('=' | ':=')? defaultValue=expression | ('=' | ':=') value=expression )?
      ( actionBody | ';' )
    ;

// --- message (Section 7.17, InvocationExpression/MessageOccurrence) ----------
messageStmt
    : 'message' simpleName? 'from' fromEnd=qualifiedName 'to' toEnd=qualifiedName ';'
    ;

// `abstract message messages: Message[0..*] nonunique :> transfers,
// actions { ... }`（Flows.sysml）のように、`from`/`to`を伴わない裸の
// `message`usage形（itemUsage/partUsage等と同型）も持つ
// （`messageStmt`は`from`/`to`必須の別構文のため衝突しない）。
// `message publish_message of Publish[1];`（17b-Sequence-Modeling.sysml）
// のように、ペイロード型節が`of Type`形を取ることがある（`: ID`単一
// セグメントとは異なり`::`区切りの型参照も受理できるようnamespacePathを
// 使う）（2026-08-28、参照実装比較レポートP2-1で発見）。
// `message submitCheckout of CheckoutRequest from storefront.submitSent to
// apiGateway.submitReceived;`（WebShopArchitecture.sysml）のように、`of Type`
// ペイロード型節と`from...to`端点節を同時に持つことがある（従来
// `messageStmt`側にのみ`from...to`があり、`messageUsage`側は非対応だった。
// 2026-08-29、235件パース失敗の要因分析で発見）。
// `message Statement1 of applicableLaw : ApplicableLaw from
// judge.statementOfLaw to adoptiveParent_1.informationOfLaw;`
// （family.sysml）のように、`of`節が「型のみ」ではなく「名前:型」の
// named payload形を取ることもある（2026-08-29、730件ベースライン
// 154件エラー要因分析で発見）。
// `message :>> setSpeedMessage = driver_a.driverBehavior.sendSetSpeed.
// sentMessage;`（Interaction Realization-1.sysml）のように、redefine節
// (:>>)の後に`= value`値代入を持つこともある（attributeUsage/portUsageと
// 同型。2026-08-29、add_messageusage_redefine_equals_value対応中に発見）。
messageUsage
    // `message heatExchange : Interfaces::HeatFlow of Interfaces::Heat
    // from environment.msgHeatSend to droneSystem.msgHeatReceive;`
    // （The-SysMLv2-Book-DroneSystemModel-Example.sysml）・`message : F, G
    // from b to c;`（FlowConnectionUsage_Invalid.sysml）のように、先頭の
    // 型節が(1)`::`修飾型参照・カンマ区切り複数型を取り、(2)`of`ペイロード
    // 型節と併用できる（従来`':' ID`と`'of' ...`が排他的代替で、`':'`側は
    // 単一IDのみだった。2026-09、参照実装比較レポートで発見）。
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'message' messageName=simpleName?
      ((':' | 'defined' 'by') conjugated='~'? typeRef=namespacePath (',' extraTypeRefs+=namespacePath)*)?
      ('of' (payloadName=simpleName ':')? payloadType=namespacePath)?
      postMult=multiplicitySpec?
      (postKind+=(':>' | ':>>' | 'subsets' | 'redefines' | '::>' | 'references' | 'crosses' | '=>') postTarget+=namespacePathList)*
      // `message :>> publish_message: Transfers::MessageTransfer { ... }`
      // （ServerSequenceRealization-2.sysml、ServerSequenceOutsideRealization-2.sysml）
      // のように、redefine節のpostTargetの直後に修飾名の型節
      // （namespacePath、先頭の`( ':' ID | 'of' ...)`とは別の位置）が
      // 続くこともある（flowUsageの第2代替と同型。2026-08-31、
      // add_messageusage_redefine_qualified_type_clause対応中に発見）。
      lateMult=multiplicitySpec?
      ((':' | 'defined' 'by') conjugated='~'? postTypeRef=namespacePath)?
      ( 'default' ('=' | ':=')? defaultValue=expression | ('=' | ':=') value=expression )?
      ( 'from'? fromEnd=namespacePath 'to' toEnd=namespacePath )?
      ( partBody | ';' )
    ;

// --- if/else (Section 7.17 IfActionUsage) -------------------------------------
// 参照: KerML.xtext / SysML.xtext の `IfActionUsage`。
// bodyはactionBodyElementの反復を許可する（decision node等と同じ方針）。
// `if i < 0 { ... } else if i == 0 { ... } else { ... }`
// （StructuredControlTest.sysml）のように、`else`直後に別の`if`を続ける
// else-if連鎖もある（従来elseElementは波括弧本体のみで、連鎖できな
// かった。`elseIf`側でifActionStmt自体を再帰参照することで、追加の
// 規則無しで任意段数の連鎖に対応する。2026-08-29、730件ベースラインの
// 154件エラー要因分析で発見）。
// `then if monitor.charge < 100 { ... }`（Control Structures Example.sysml）
// のように、先頭に裸`then`を持つこともある（assignmentStmt/
// performActionStmt等と同じ考え方。2026-08-29、連鎖的に発見）。
ifActionStmt
    : isThen='then'? 'if' condition=expression ( thenAction=bodyAction | '{' thenElement+=actionBodyElement* '}' )
      ( 'else' ( elseIf=ifActionStmt | elseAction=bodyAction | '{' elseElement+=actionBodyElement* '}' ) )?
    ;

// 制御の本体に書く action の宣言（`if c action a { ... } else action b { ... }`。参照実装の ActionBodyParameter。2026-12-28）
bodyAction
    : isAction='action' simpleName? featureTail actionBody
    ;

// `if '前方衝突を警告する'.'警告灯' then '前方衝突警告灯'::'警告灯を
// ONにする'; else '前方衝突警告灯'::'警告灯をOFFにする';`
// （adas-sysmlv2-main、実モデル）のように、既存ノード（flow文・accept
// アクション等）の直後に続く、波括弧なしの`if <式> then <参照>;`+
// `else <参照>;`というガード付きsuccession短縮形（波括弧必須の
// `ifActionStmt`とは別物）を持つ。公式Xtext文法の`ActionTargetSuccession`
// （`GuardedTargetSuccession`＝`GuardExpressionMember('if'式) 'then'
// TransitionSuccessionMember`、`DefaultTargetSuccession`＝`'else'
// TransitionSuccessionMember`）に対応する。`if`直後の波括弧有無で
// `ifActionStmt`と曖昧性なく区別できる。連鎖の意味解釈はbareThenStmt/
// bareFirstStmtと同じ方針でlinter.py側の仕事とし、本パーサの範囲外と
// する。参照対象は`::`区切りも実在するため`namespacePath`を使う。
// `if (true) then action pathA;`（dfa-coverage-advanced.sysml）のように、
// 遷移先参照の前に`action`キーワードが付くこともある（2026-08-31、
// add_guardedtargetsuccession_action_prefix_target対応中に発見）。
guardedTargetSuccessionStmt
    : 'if' guard=expression 'then' 'action'? target=namespacePath ';'
    ;

defaultTargetSuccessionStmt
    : 'else' target=namespacePath ';'
    ;

// --- action usage（ネストしたaction, Section 7.17） ---------------------------
// bodyにactionBodyElementの反復を許可し、有用なネストを可能にする。
// `while`ガード（`action X while cond { ... }`）は公式のWhileLoopAction
// Usageを簡略化した形（ループの継続条件）。
// `abstract ref action performedActions: Action[0..*] :> actions,
// enactedPerformances { ... }`（Parts.sysml）のように、他のusage
// キーワード規則と同型のredefinition機能一式（visibility・ref・名前
// 省略・型節+多重度・pre/post redefine節）を持つ。
// `private ref action thisConnection = self;`（Flows.sysml）のように、
// 他のusage規則（item/attribute/requirement等）と同じ`=`値代入も持つ。
// `then private action whileLoop while index <= size(seq) { ... }`
// （Actions.sysml、LoopActionのfor-loop展開）のように、直前ノードとの
// 暗黙の連鎖を表す先頭の裸`then`も持つ（assignmentStmt/performActionStmt
// と同じ考え方）。
// `action <'xxx'> Name { ... }`のように、attributeUsageと同じ配置
// （キーワード直後・名前の前）でShortName注釈を取りうる。
// `individual action a : AP1;`/`individual action :>> a : IA2;`
// （IndividualTest.sysml）のように、`individual`はusage側にも付く
// プレフィックス修飾子（2026-08-28、参照実装比較レポートP0-3で発見）。
// `action subfunctions[*] : Function :>> subactions;`（CoSMAPackage.sysml）
// のように、名前の直後に多重度、その後に型節という順序もある
// （partUsage/portUsageと同じpreMult/postMult設計、2026-08-28、
// 730件回帰チェックで発見）。
// `variant action a1; variant action a2;`（VariabilityTest.sysml）のように、
// Variability機能の先頭修飾子がここにも付く（partDefと同じ理由、
// 2026-08-28）。
// `loop action charging { ... } until charging.monitor.charge >= 100;`
// （Control Structures Example.sysml）のように、named action usage
// 自体に`loop`前置修飾子が付き、ループとして扱われることを示すことも
// ある（body直後の`until`節は既存のuntilGuardで対応済み。2026-08-29、
// 連鎖的に発見）。
// `#Security action a { ... }`（Metadata_valid.sysml(xpect)）のように、
// `#Type`前置メタデータ注釈を持つこともある（2026-08-29、
// add_actionusagestmt_flowcontrolnode_prefix_metadata対応中に発見）。
actionUsageStmt
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? isLoop='loop'? prefixMetadataAnnotation* 'action' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName?
      // `action 'provide power': 'Provide Power'{ ... }`（3a-Function-based
      // Behavior-1.sysml）のように、型節がQUOTED_NAMEを取ることがある
      // （2026-08-28、730件パース失敗の要因分析で発見）。
      // `then action 'destroy connection of trailer to vehicle' :
      // OccurrenceFunctions::destroy { ... }`（3c-Function-based
      // Behavior-structure mod-1.sysml）のように、`::`修飾名も取ることが
      // ある（従来`ID | QUOTED_NAME`単体決め打ちだったため`namespacePath`
      // へ差し替える。2026-08-29、
      // add_actionusagestmt_qualified_type対応中に発見）。
      // `action b: ABlock, AnActivity;`（ActionUsage_invalid.sysml）の
      // ように、型節がカンマ区切りの複数型を取ることがある（従来単一型
      // のみだった。2026-09、参照実装比較レポートで発見）。
      // `action monitoringCycle loop { ... } until drone.flying == null;`（名前の後の loop。`while` と同じ位置）
      // （フォルダ単位のコーパスの sysmod。参照実装は構文エラーを出さない。2026-10-23）
      featureTail
      ( 'while' guard=expression | postLoop='loop' )?
      // `action x if c { ... }`・`action x for i in s { ... }`（名前のある if・for。参照実装は受け付ける。2026-12-28）
      // `then action aLoop while i > 0 { ... } until b;`
      // （StructuredControlTest.sysml）のように、`while`ガード付きの
      // named action usageは、body直後に継続条件`until <cond>`を
      // 持つこともある（従来この節が無かった。2026-08-29、730件
      // ベースラインの154件エラー要因分析で発見）。
      // `action stop terminate;`（Terminate Actions Example-1.sysml）の
      // ように、named action usage自体の本体が波括弧無しの`terminate;`
      // 単体であることもある（2026-08-29、連鎖的に発見）。
      ( actionBody ( 'until' untilGuard=expression ';' )? | bodyAction ( 'until' untilGuard=expression ';' )? | terminateActionStmt | ifActionStmt | forLoopActionStmt | ';' )
    ;

// --- フェーズ2: requirement の doc (8.2.2.21) -------------------------------
// 参照: SysML.xtext の `Documentation`。`doc` の本体は文字列リテラルではなく
// `body = REGULAR_COMMENT`、すなわち `/* ... */` 形式のブロックコメント。
//
// requirementBodyElementはdocumentationStmtのみ（simpleNameは任意）で
// 表す。専用のdocMember規則は持たない。
// `requirement def <'FLR-R001'> PropellantLoadingRequirement { ... }`
// （FunctionalRequirementsPackage.sysml）のように、ShortName注釈（山括弧の
// 短縮名）を持つことがある（2026-08-28、730件回帰チェックで発見。
// requirementUsageへは既にP1-1で追加済みだったが、requirementDefへの
// 追加を見落としていた）。
requirementDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'requirement' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')? simpleName? inheritanceClause? ( '{' requirementBodyElement* '}' | ';' )
    ;

// 公式コーパスの`requirement def RequirementCheck { ... }`
// （Requirements.sysml）は本体内で`subjectUsage`（`subject subj :
// Anything[1] { ... }`）・`partUsage`（`ref part actors : Part[0..*]
// { ... }`）・`constraintUsage`（`constraint assumptions :>> ...;`）・
// `requirementUsage`（`abstract requirement subrequirements[0..*] :>
// requirementChecks, constraints { ... }`）を広く使うため、他の`_def`と
// 同様`partBodyElement`へ全面委譲する。
requirementBodyElement
    : partBodyElement
    ;

// `concern`キーワードは`requirement`と完全に同型の定義・usage双方を持つ
// （`concern def ConcernCheck :> RequirementCheck { ref concern :>> self:
// ConcernCheck; }`、Requirements.sysmlのみ）ため、requirementDefと同型に
// する。
concernDef
    // `#extendedConcern concern def ReliableDelivery { ... }`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'concern' 'def' ('<' shortName=(ID | QUOTED_NAME) '>')?
      simpleName? inheritanceClause? ( partBody | ';' )
    ;

// --- フェーズ2: state の entry (8.2.2.18) -----------------------------------
// 参照: SysML.xtext の `EntryActionMember`（`kind = EntryActionKind` = 'entry'）。
// StateActionUsage の完全な一般形（インライン定義等）は未対応。既存アクションへの
// 参照 (`entry act1;`) のみサポート。
// `state def S1 parallel { ... }`（TransitionUsage_invalid.sysml.xt）のように、
// 直交(orthogonal)状態を表す`parallel`修飾子が本体の直前に付きうる
// （2026-08-28、StateTest.sysmlの調査で発見。実コーパスで10件超）。
stateDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'state' 'def' simpleName? inheritanceClause? isParallel='parallel'? ( stateBody | ';' )
    ;

stateBody
    : '{' stateBodyElement* '}'
    ;

// nested `state def Sub;`と bare形の`state Sub;`（usage）はどちらも
// symbolとして登録され、transitionのsource/targetから参照できる
// （`_find_state_in_symbols`が見る`TRANSITION_ENDPOINT_NODE_TYPES`には
// state_def・state_usageの両方が入っている。以前このコメントは「usageは
// 認識しない」と書いていたが、2026-09-07時点のコードとは合っていない）。
//
// ただし参照できるのは**単純名の場合だけ**である。`then S2.S3;`のような
// 修飾名はパーサーが`S2::S3`へ正規化するが、シンボル表は入れ子を保持せず
// package直下に平坦登録するため解決できない。この形は
// `_transition_endpoint_is_missing`（state_machine_rules.py）が判定対象外に
// している（型・入れ子の解決が入るまでは検出漏れを許容する）。
stateBodyElement
    : entryActionMember
    | doActionMember
    | exitActionMember
    | stateDef
    // `state s { ... action def VehicleStartSignal; ... }`
    // （StopWatchStates.sysml）のように、state本体内に別の`action def`を
    // ネストさせる構文も使われる（stateDefと同じくpartBodyElementの
    // fix_nested_partdef_in_partbodyと同型のギャップ。2026-08-28、
    // 730件パース失敗の要因分析で発見）。
    | actionDef
    | stateUsage
    | transitionStmt
    | bindingConnector
    | successionStmt
    // `succession stateSequencing first [0..1] exclusiveStates then
    // [0..1] exclusiveStates { ... }`（States.sysml、state def本体内）。
    | successionUsage
    | attributeUsage
    | initialTransitionMember
    // `doc /* ... */`（States.sysml、state def本体直下）・
    // `assert constraint { ... }`（同ファイル）も、他のpartBodyElement系と
    // 同様stateBodyElementに登録する。
    | documentationStmt
    | bareDocComment
    | assertConstraintUsage
    // `constraint { DurationOf(maintenance) <= 48 [h] }`（Time
    // Constraints.sysml、VehicleModel_2_Simplified.sysml）のように、
    // `assert`を伴わない裸のconstraintUsageもstate本体直下で使われる
    // （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
    | constraintUsage
    // `action :>> subactions :> middle { doc ... }`（States.sysml）の
    // ように、名前省略の裸の`action`usage形もstate def本体で使える
    // （entry/do/exit ActionMemberは'entry'/'do'/'exit'から始まるため
    // 語彙的な衝突はない）。
    | actionUsageStmt
    // `ref vehicle : Vehicle;`（VehicleModel.sysml、5-State-based
    // Behavior-1.sysml）のように、型キーワードを伴わない裸のfeatureUsage
    // もstate def本体内に書ける（2026-08-28、730件回帰チェックで発見）。
    | featureUsage
    // `accept s : Sig do action D then S2;`のような、`transition ...
    // first`を伴わない暗黙遷移形（2026-08-28、730件回帰チェックで発見）。
    | implicitTransitionStmt
    // `accept cl:CallGiveItems via tellu.APIS_HTTP do action { ... }`
    // （AHFNorwayTopics.sysml）のように、`then target;`を伴わない単独の
    // acceptActionStmt（`do action {...}`本体形）もstate本体直下に書ける
    // （従来stateBodyElementにはimplicitTransitionStmt（`accept ... then
    // target;`必須）しか登録されておらず非対称だった。2026-08-29、
    // add_ahfnorwaytopics_composite_gaps対応中に発見）。
    | acceptActionStmt
    // `state def Counting { part counter : Counter; ... }`
    // （AssignmentTest.sysml）のように、partUsageもstateBodyElement内に
    // 書ける（attributeUsage/featureUsage/actionUsageStmtは登録済みで
    // 非対称だった。2026-08-29、235件パース失敗の要因分析で発見）。
    | partUsage
    // `state def VehicleStates { in operatingVehicle : Vehicle; }`
    // （State Actions.sysml）のように、`in`/`out`方向付きパラメータ宣言
    // （actionParameter）もstateBodyElement内に書ける（part/objective本体
    // はpartBodyElement経由で既に対応済みで非対称だった。partUsageと
    // 同根の不足。2026-08-29、235件パース失敗の要因分析で発見）。
    | actionParameter
    // `state def VehicleStates { port ignitionPort : IgnitionPort; ... }`
    // のように、port・item の usage も state def 本体に書ける（公式文法では
    // state 本体に定義本体の要素なら何でも書ける。partUsage と同根の不足。
    // 2026-10-15、Pilot との差分評価（eval/pilot_parity）で発見）。
    | portUsage
    | itemUsage
    | attributeDef
    | importStmt
    | flowUsage
    | connectUsage
    | connectionUsage
    | portDef
    | textualRepresentationStmt
    | featureDef
    | aliasStmt
    | satisfyRequirementUsage
    | enumDef
    | enumUsage
    | caseUsage
    | analysisCaseUsage
    | verificationCaseUsage
    | useCaseUsage
    | calculationUsage
    | calculationDef
    | constraintDef
    | itemDef
    | actorUsage
    | viewUsage
    | viewpointUsage
    | renderingUsage
    | requirementUsage
    | concernDef
    | concernUsage
    | eventOccurrenceUsageStmt
    | occurrenceUsage
    | connectionEndMember
    | allocationUsage
    | messageUsage
    | interfaceUsage
    | performActionStmt
    | dependencyStmt
    | portionUsageStmt
    | individualUsage
    | metadataUsage
    | partDef
    | viewDef
    | viewpointDef
    | renderingDef
    | metadataDef
    | requirementDef
    | connectionDef
    | interfaceDef
    | allocationDef
    | flowDef
    | caseDef
    | analysisCaseDef
    | verificationCaseDef
    | useCaseDef
    | occurrenceDef
    | individualDef
    | interactionDef
    | exhibitStateUsageStmt
    | commentStmt
    | includeUseCaseUsage
    | bareIncludeStmt
    | packageDef
    ;

// bodyにstateBodyElementの反復を許可し、`state On { entry action ...;
// do action ...; exit action ...; }`のような実用上必要な形をサポートする。
// `abstract ref state exhibitedStates: StateAction[0..*] :> stateActions,
// performedActions { ... }`（Parts.sysml）・`ref state self: StateAction
// :>> Action::self, StatePerformance::self;`（States.sysml）のように、
// `ref`修飾子・型節・redefine節（itemUsage/partUsage等と同型）も持つ。
// `state s parallel { ... }`（StateTest.sysml）・`exhibit state
// vehicleStates parallel { ... }`（VehicleModel_2_Simplified.sysml）の
// ように、直交(orthogonal)状態を表す`parallel`修飾子が本体の直前に付きうる
// （2026-08-28、StateTest.sysmlの調査で発見。実コーパスで10件超）。
// `state 'vehicle states': 'Vehicle States' parallel { ... }`
// （5-State-based Behavior-1.sysml）のように、型節がQUOTED_NAMEを取る
// ことがある（2026-08-28、730件パース失敗の要因分析で発見）。
// `then state wait;`（AssignmentTest.sysml）のように、`then`前置を持ち
// うる（他の多くの規則（performActionStmt等）では既に`isThen`対応済み
// で非対称だった。2026-08-29、235件パース失敗の要因分析で発見）。
stateUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'state' simpleName?
      featureTail
      isParallel='parallel'?
      ( stateBody | ';' )
    ;

// --- 初期遷移の省略形（`entry; then Off;`） ------------------------------------
// 参照: SysML.xtext の `entry_action_member_with_transition:
// entry_action_member entry_transition_member*`
// （`entry_transition_member: (guarded_target_succession | KW_THEN
// target_succession) ";"`）。ここでは`entry;`（既存のentryActionMember、
// 名前参照なしの形）と、独立した「ソース無し遷移」（暗黙の初期状態からの
// 遷移）の2つの文として扱い、既存の`transition`ノード形状を再利用する。
// `_check_transition`（linter.py:1346）は`source`が`None`の場合チェックを
// スキップするため安全。
initialTransitionMember
    : 'then' target=qualifiedName ';'
    ;

// --- binding connector / succession (8.2.2.13) ---------------------------------
// `_check_binding_connector`/`_check_succession_connector`
// （linter.py:1560,1578）は`self.connections`（connection_defのみが登録
// される）を走査して呼ばれるため、現状はトップレベルのbinding_connector/
// successionノードに対して実際には発火しない（連携未整備、linter.py側の
// 設計）。それでも構文的完全性のため、connectorEndを再利用して実装する。
// `binding [1] bind [0..*] base.edges = [0..*] be;`（ShapeItems.sysml、
// 公式コーパス全体で51件）のように、名前付き（常に`binding`固定）+
// 自体の多重度（常に`[1]`固定）+各end側の多重度を伴う形も持つ。名前・
// 各種多重度はいずれも省略可能にし、既存の裸形（`bind a = b;`・`bind a =
// b { doc ... }`）とも共存させる。多重度は`connMult`（コネクタ自体）・
// `leftMult`/`rightMult`（各end）と別ラベルにして曖昧性・list-getter化を
// 避ける。
// `bind LDW::'レーンモデルを生成する'.'カメラ画角' = 'カメラ画角';`
// （adas-sysmlv2-main、実モデル、5件）のように、端点が`::`と`.`を
// 混在させる場合もあるため、connectUsageと同じ考え方で端点は
// `connectorEnd`ではなく`connectorEndPath`（`.`/`::`両対応）を使う
// （共有`connectorEnd`自体は他の参照元への影響を避けるため変更しない）。
// `ref bind chargePort = battery.chargeInPort;`
// （The-SysMLv2-Book-DroneSystemModel-Example.sysml）のように、他のusage
// 系規則と同じ`ref`修飾子が付きうる（2026-08-28、コーパス全体1件のみだが
// 公式の書籍例で確認）。
// `binding ab bind a = b;`・`binding ab1 : AB bind a = b;`
// （ConnectionTest.sysml）のように、`'binding'`キーワード自体が明示的に
// 付き、その後に実際の名前（+任意で型節）が続く形もある。従来
// `simpleName?`は「常に'binding'という文字列そのものが名前」という
// 前提（上記コメントの51件、いずれも`binding [mult] bind ...`で名前が
// 続かない）で設計されていたが、この反例により`'binding'`キーワード
// 自体を明示的な予約語として切り出す必要がある（切り出した後もキーワード
// のみで名前が続かない51件の既存形は、キーワード+名前省略として引き続き
// 正しく解釈できる）。2026-08-29、
// add_connectionendmember_leading_multiplicity対応中に連鎖的に発見。
bindingConnector
    : variability='variant'? isRef='ref'? 'binding'? simpleName? (':' typeRef=ID)? connMult=multiplicitySpec? 'bind'
      leftMult=multiplicitySpec? leftEnd=connectorEndPath '='
      rightMult=multiplicitySpec? rightEnd=connectorEndPath
      ( partBody | ';' )
    ;

// `first start then continue { doc /* ... */ }`（3a-Function-based
// Behavior-1.sysml）のように、`;`終端の代わりに`{ doc ... }`という本体を
// 持つこともある（transitionStmt/successionUsage等と同型。2026-08-29、
// add_successionstmt_body対応中に発見）。
successionStmt
    // `first [0..1]setupProject then [0..1]specifyBrownfieldSystem;`（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    : 'first' firstMult=multiplicitySpec? firstEnd=connectorEnd 'then' thenMult=multiplicitySpec? thenEnd=connectorEnd
      ( partBody | ';' )
    ;

// `succession causalOrdering first [nCauses] causes.startShot then
// [nEffects] effects { doc ...; attribute nCauses = size(causes);
// attribute nEffects = size(effects); }`（CausationConnections.sysml）・
// `succession stateSequencing first [0..1] exclusiveStates then [0..1]
// exclusiveStates { doc ... }`（States.sysml）・`succession [seBeforeNum]
// first [0..1] sourceEvent then [0..1] self;`（Flows.sysml）のように、
// `succession`キーワード自体（`successionStmt`は無名の`first ... then
// ...;`のみ）・名前・先頭多重度・connectorEnd側の多重度・bodyを持つ。
// 公式コーパスの.sysmlファイル3件で確認した範囲（名前と先頭多重度は
// 排他的に使われ同時出現例が無い）に絞って実装する。
// `succession flow onOffCmdFlow from sendOnOffCmd.onOffCmd to
// produceDirectedLight.onOffCmd;`（FlashlightExample.sysml）のように、
// successionとflowを組み合わせた複合キーワード形（SuccessionFlowUsage）が
// ある。`first`/`then`形とは終端の書き方が異なる（`from`/`to` +
// namespacePath、connectorEndではない）ため、別代替として持つ
// （2026-08-28、参照実装比較レポートP2-2で発見）。
// `succession s1 : AB first a then b;`（ConnectionTest.sysml）のように、
// 名前の後に型節（`: AB`）を置くこともある（従来この代替は型節を
// 一切持たなかった。2026-08-29、
// add_connectionendmember_leading_multiplicity対応中に連鎖的に発見）。
// `public succession S first A1 if x == 0 then A2;`（DecisionTest.sysml）の
// ように、`first`側と`then`側の間にガード付き継続条件`if <cond>`を
// 挟むこともある（bareFirstStmtのguardedFirstThenと同じ理由。2026-08-29、
// 730件ベースライン154件エラー要因分析で発見）。
successionUsage
    : visibilityIndicator? variability='variant'? 'succession' simpleName? (':' typeRef=ID)? multiplicitySpec?
      'first' firstMult=multiplicitySpec? firstEnd=connectorEnd
      ('if' guard=expression)?
      'then' thenMult=multiplicitySpec? thenEnd=connectorEnd
      ( partBody | ';' )                                # successionUsageFirstThen
    // `succession flow x.p to a1.aa.receiver;`（PartTest.sysml）のように、
    // `from`キーワードが省略され、sourceのnamespacePathが直接書かれる
    // 短縮形もある（flowUsageの`from`省略bare形と同型のギャップ。
    // 2026-08-29、add_nested_packagedef_in_partbody対応中に連鎖的に
    // 発見）。
    // `succession flow of Command from receive to validate;`
    // （dfa-coverage-advanced.sysml）のように、flowUsageと同様のペイロード
    // 型節`of Type`を持つこともある（従来この代替は型節を一切持たな
    // かった。2026-08-31、add_successionusageflow_of_type_clause対応中に
    // 発見）。
    | visibilityIndicator? variability='variant'? 'succession' 'flow' simpleName?
      ( 'of' itemType=namespacePath )?
      ( 'from' fromEnd=namespacePath 'to' toEnd=namespacePath
      | fromEnd=namespacePath 'to' toEnd=namespacePath
      )? ( partBody | ';' )                                                             # successionUsageFlow
    ;

// --- bare first/then（action/part本体内の連鎖チェーン形） --------------------
// 参照: KerML.xtext の`flow_control_stmt`の`KW_FIRST simple_id ";"` /
// `KW_THEN (simple_id | control_node_ref) ";"`分岐。action本体/part本体
// 双方に含まれる。`first A then B;`という1文の組み合わせとは異なり、
// `first A;`と`then B;`はそれぞれ独立した文である点に注意
// （`first start; then fork1; then X;`は「start→fork1」「fork1→X」という
// 連鎖の意図だが、構文上は3つの独立した文で、連鎖の意味解釈はlinter.py側
// の仕事であり本パーサーの範囲外）。
// `first focus if focus.image.isWellFocused then shoot;`（Conditional
// Succession Example-1.sysml）のように、`first <name>`直後に区切りの`;`を
// 挟まず、ガード付き継続節`if <cond> then <target>`を直接続けることも
// ある（従来この代替は無く、`first A;`単体形のみ受理していた。
// 2026-08-29、730件ベースライン154件エラー要因分析で発見）。
// `private first A3;`（DecisionTest.sysml）のように、visibilityIndicator
// （private/public/protected）を伴うこともある（同ファイル内で連鎖的に
// 発見）。
bareFirstStmt
    : visibilityIndicator? 'first' target=namespacePath ('if' guard=expression 'then' thenTarget=qualifiedName)? ( partBody | ';' )
    ;

bareThenStmt
    : 'then' target=qualifiedName ';'
    ;

// --- action flow statement (8.2.2.13 flow_stmt, action本体専用) -------------
// 参照: KerML.xtext の`flow_stmt: flow_of_stmt | flow_from_stmt |
// flow_short_stmt | succession_flow_stmt`。action本体にのみ含まれ
// part本体には含まれない（part本体内のflowは`flowUsage`が別途担当）。
// `flow <path> to <path>;`（flow_short_stmt）と`flow from <path> to
// <path>;`（flow_from_stmt）の両方に対応する（`'Boil Water'.w`のような
// 単一引用符を含むパスもqualifiedNameのQUOTED_NAME対応により動作する）。
actionFlowStmt
    : 'flow' 'from' fromPath=qualifiedName 'to' toPath=qualifiedName ';'  # actionFlowFrom
    | 'flow' fromPath=qualifiedName 'to' toPath=qualifiedName ';'         # actionFlowShort
    ;

// 参照: SysML.xtext の `EntryActionMember`/`DoActionMember`/`ExitActionMember`
// （`kind = EntryActionKind` 等）。`_check_state_actions`（linter.py:3535）が
// 読む `kind` フィールド（"entry"/"do"/"exit"）を持たせる。'action'キーワードと
// 参照先アクション名はどちらも省略可（`entry;` 単体も許可）。
// `entry action entryAction :>> 'entry';`・`do action doAction: Action
// :>> 'do';`・`exit action exitAction: Action :>> 'exit';`（States.sysml）
// のように、型節（`: Action`）・redefine節（`:>>`、対象は`entry`/`do`/
// `exit`自体が予約語のためQUOTED_NAMEで囲む）も持つ。
// `entry assign counter.count := 0;`（AssignmentTest.sysml）のように、
// doActionMemberの`do send ...`と同型のインライン代入アクションも
// 単独のentry-actionメンバーとして書ける（2026-08-29、235件パース失敗の
// 要因分析で発見）。
// `entry performSelfTest{ in vehicle = operatingVehicle; }`
// （State Actions.sysml）のように、参照直後に`;`終端の代わりに
// `{ actionBodyElement* }`本体を持つこともある（2026-08-29、235件
// パース失敗の要因分析で発見）。
entryActionMember
    // `entry action x;`（action を宣言）と `entry x;`（既存の action を参照）を区別する（isAction。2026-10-23）
    : visibilityIndicator? 'entry' ';'
    | visibilityIndicator? 'entry' isAction='action' simpleName? featureTail ( actionBody | ';' )
    | visibilityIndicator? 'entry' ref=qualifiedName featureTail ( actionBody | ';' )
    | visibilityIndicator? 'entry' assign=assignmentStmt
    // `entry send new CallGiveItems("All the items") via apisp.APIS_HTTP;`
    // （AHFNorwayTopics.sysml）のように、doActionMemberの`do send ...`と
    // 同型のインラインsendアクションを、単独のentry-actionメンバーとしても
    // 書ける（2026-08-29、add_ahfnorwaytopics_composite_gaps対応中に発見）。
    | visibilityIndicator? 'entry' inlineSendOrAccept ( actionBody | ';' )
    ;

// `do send new Sig(T.s.x) to p;`（StateTest.sysml、公式xpectテスト）のように、
// transitionStmt/implicitTransitionStmtの`do`節と同じインラインsend
// アクションを、単独のdo-actionメンバーとしても書ける（2026-08-28、
// 730件回帰チェックで発見。実コーパスでも10件超）。
// `do assign counter.count := counter.count + 1;`（AssignmentTest.sysml）
// のように、entryActionMemberと同型のインライン代入アクションも
// doActionMemberで書ける（2026-08-29、235件パース失敗の要因分析で発見）。
// `do action providePower { ... }`（State Actions.sysml）のように、
// 参照直後に`;`終端の代わりに`{ actionBodyElement* }`本体を持つことも
// ある（2026-08-29、235件パース失敗の要因分析で発見）。
doActionMember
    : visibilityIndicator? 'do' ';'
    | visibilityIndicator? 'do' isAction='action' simpleName? featureTail ( actionBody | ';' )
    | visibilityIndicator? 'do' ref=qualifiedName featureTail ( actionBody | ';' )
    | visibilityIndicator? 'do' inlineSendOrAccept ( actionBody | ';' )
    | visibilityIndicator? 'do' assign=assignmentStmt
    ;

// `exit action applyParkingBrake { ... }`（State Actions.sysml）のように、
// 参照直後に`;`終端の代わりに`{ actionBodyElement* }`本体を持つことも
// ある（2026-08-29、235件パース失敗の要因分析で発見）。
exitActionMember
    : visibilityIndicator? 'exit' ';'
    | visibilityIndicator? 'exit' isAction='action' simpleName? featureTail ( actionBody | ';' )
    | visibilityIndicator? 'exit' ref=qualifiedName featureTail ( actionBody | ';' )
    // `exit send new Status("recharged") via hmi;`（do と同じインラインの send。advent-of-sysml-v2 lesson18）
    | visibilityIndicator? 'exit' inlineSendOrAccept ( actionBody | ';' )
    | visibilityIndicator? 'exit' assign=assignmentStmt
    ;

// --- transition (8.2.2.18) -------------------------------------------------------
// 参照: SysML.xtext の `transition_stmt` 系。`accept`/`if`/`do`は
// いずれも省略可。`if`節には式文法をそのまま再利用する。
// `_check_transition`（linter.py:1346）は `source`/`target` のみ必須。
// `_check_transition_advanced`/`_check_transition_advanced_structure`
// （linter.py:1694,3577）はtrigger/guard/effectそれぞれに正しい`kind`タグ
// （"trigger"/"guard"/"effect"）を要求するため、それに合わせて組み立てる。
// `entry; then X;`のような初期遷移の省略形（KW_ENTRY直後にKW_THENが続く形）は
// 未対応。
// `transition aTransition first start accept apayload: Anything via
// receiver then done;`（Actions.sysml）のように、`accept`パラメータに
// 型節（`: Anything`）と`via`節（受信ポート/参照）が付く形も持つ。
// source/trigger/via/effect/targetはいずれも`::`修飾された参照
// （例: `transition first Sub::off then Sub::on;`）を取りうるため、
// qualifiedNameではなくnamespacePathを使う（2026-08-28、参照実装比較
// レポートP0-1で発見）。
// `accept when 'sense temperature'.temp > vehicle1_c1.Tmax`（変化トリガー、
// ChangeTriggerKind）・`accept at vehicle1_c1.maintenanceTime`（時刻トリガー、
// TimeTriggerKind）は、既存の`trigger=namespacePath`（単純な信号参照）とは
// 別の代替として持つ（2026-08-28、参照実装比較レポートP0-5で発見。
// `5-State-based Behavior-1a.sysml`で確認）。
// `accept after 48[h]`（Change and Time Triggers.sysml、Local Clock
// Example.sysml）のように、`after`継続時間（タイムアウト）トリガーも
// `when`/`at`と同型の代替として持つ（2026-08-29、235件パース失敗の
// 要因分析で発見）。
transitionTrigger
    // `accept x : Sig when flag via p`（受け取るものの名前・型と時間や条件の両方）と、時間や条件の
    // 後の `via` も公式文法の AcceptParameterPart にある（参照実装で確認、2026-12-25）
    : acceptPayload? triggerKind=('when' | 'at' | 'after') triggerExpr=expression ('via' via=namespacePath)?
    | acceptPayload ('via' via=namespacePath)?
    ;

// `do send new 'Start Signal'() to vehicle1_c1.vehicleController`のように、
// `do`節は既存アクション参照（`effect=namespacePath`）だけでなく、その場で
// 組み立てるsendアクションも効果として持てる（2026-08-28、参照実装比較
// レポートP0-5で発見）。ペイロードは`new X()`（newExpr）等の式一般を
// 受理する必要があるため、`sendActionStmt`の`payload=namespacePath`
// （単純参照のみ）は再利用せず、この文脈専用に`expression`を使う。
// また`sendActionStmt`は独自の`;`終端を持つため、`then`まで続く
// transitionStmt本体には埋め込めない（終端記号が重複してしまう）。
// `do action undockFromStation : UndockFromStation {in undockCommand = ...;}`
// （MiningFrigate.sysml）のように、'action'代替は無名参照だけでなく、
// 型節（':' typeRef）・インライン本体（actionBody）を
// 持つ名前付きアクション定義も取りうる（2026-09、参照実装比較レポートで
// 発見）。
transitionEffect
    : inlineSendOrAccept ( hasBody=actionBody )?
    | isAction='action' simpleName? featureTail (actionBody)?
    | effect=namespacePath featureTail (actionBody)?
    | effectAssignment
    ;

// 遷移の `do assign x := v then s;`・`do action a : A assign x := v { ... } then s;`（2026-12-28）
effectAssignment
    : (isAction='action' ('<' shortName=(ID | QUOTED_NAME) '>')? actionName=simpleName? nodeSpecialization?)?
      isAssign='assign' target=namespacePath op=('=' | ':=') value=expression actionBody?
    ;

// `then launch { doc /* ... */ }`（MissionPackage.sysml）のように、
// 遷移先（target）に`;`終端だけでなく`{ doc ... }`という本体も付く
// ことがある（lambdaParamと同型のdocのみ本体。2026-08-29、235件パース
// 失敗の要因分析で発見）。
// `transition initial then off;`（5-State-based Behavior-1.sysml）の
// ように、名前（`initial`）はあるが`first source`節が完全に省略される
// ことがある（初期遷移相当の短縮形。`transition`自体が固有のキーワード
// のため他規則との曖昧性は生じない。2026-08-29、235件パース失敗の
// 要因分析で発見）。
transitionStmt
    // 公式文法は `'transition' (UsageDeclaration 'first')? FeatureChainMember ...`。`first` が無いときの名前に
    // 見えるものは始点（`transition Actions::Action::start then ABSOff;`・`transition racing.'a'.'b' accept E then s;`。
    // 3 つ目の held-out、Bruce Douglass の書籍の例。以前は名前として読み、修飾名・連鎖で構文エラーになった。2026-11-05）
    : 'transition' ( simpleName? 'first' source=namespacePath | bareSource=namespacePath )?
      ( 'accept' transitionTrigger )?
      ( 'if' guard=expression )?
      ( 'do' transitionEffect )?
      'then' target=namespacePath
      // 本体は公式の ActionBody（SysML.xtext の TransitionUsage 末尾、
      // `';' | '{' ActionBodyItem* '}'`）。以前は doc だけを受理しており、
      // `transition first Red then Green { accept t : Tick; }` のような正しい形を
      // パースエラーにしていた（2026-09-24、参照実装0.62.0はエラー0件）。
      // 本体の accept は遷移のトリガーではなく本体に含まれるアクションで、
      // トリガーは `first X accept T then Y` の位置のものだけ。
      ( actionBody | ';' )
    ;

// `accept s : Sig do action D then S2;`・`accept Exit then done;`
// （StateTest.sysml、公式xpectテスト、noErrors指定）のように、`transition
// ... first`を伴わない暗黙遷移形がある。囲むstate自体が暗黙のsourceとなる
// （transformer側でsource=Noneにし、_check_transitionがNoneならスキップする
// 既存の仕様、initialTransitionMemberと同じ扱いにする）。accept/if/doの
// いずれか最低1つが無いと、`then target;`のみの`initialTransitionMember`
// と完全に同形になり曖昧になるため、3つの代替（accept起点/if起点/do起点）
// でそれぞれ最低1つの存在を強制する（2026-08-28、730件回帰チェックで発見）。
implicitTransitionStmt
    : 'accept' transitionTrigger ( 'if' guard=expression )? ( 'do' transitionEffect )? 'then' target=namespacePath ';'
    | 'if' guard=expression ( 'do' transitionEffect )? 'then' target=namespacePath ';'
    | 'do' transitionEffect 'then' target=namespacePath ';'
    ;

// --- 式 (KerMLExpressions.xtext) -----------------------------------------------
// 参照: KerMLExpressions.xtext の演算子優先順位階層（低い方から）
// ConditionalExpression > NullCoalescing > Implies > Or > Xor > And >
// EqualityExpression > ClassificationExpression > RelationalExpression >
// RangeExpression > AdditiveExpression > MultiplicativeExpression >
// ExponentiationExpression > UnaryExpression > PrimaryExpression。
// 全15階層のうち、比較・算術という実際に必要になった範囲
// （Equality/Relational/Additive/Multiplicative + 単項マイナス/not）のみ実装する。
// ANTLR4の直接左再帰では「先に書いた選択肢ほど強く結合する」規則を使うため、
// 上記の優先順位を選択肢の順序（単項マイナス/not > 乗除 > 加減 > 比較 > 等価）で
// 表現している（単項マイナスは乗除より強く結合しなければならない点に注意。
// equality/relationalより弱い順序で書くと、`-x > 0` が `-(x > 0)` と
// 解釈されてしまう）。
// `not`は単項マイナスと同じ優先順位（同階層）にする。
// `#(...)`はKerMLのインデックスアクセス式（例: `mRefs#(1)`、
// `mRef.mRefs#(1)`。公式コーパスで6ファイル・99件使用）。通常の算術演算子
// より結合が強い後置演算子として、mulDivExprより前に置く。
expression
    : '-' expression                                            # unaryMinusExpr
    | '+' expression                                            # unaryPlusExpr
    // `filter ~(as A).z;`・`x = ~3;`（MetadataUsage_Invalid.sysml）のように、
    // KerMLのUnaryExpressionには'-'/'not'に加えて'~'（ビット否定/補数）
    // 単項演算子もある（従来'~'はportUsage等の型節の共役修飾専用だった。
    // 2026-09、参照実装比較レポートで発見）。
    | 'not' expression                                          # notExpr
    | '~' expression                                            # bitwiseNotExpr
    | expression '#' '(' expression ')'                         # indexExpr
    // `(that as Action).this`（Actions.sysml）・`(that as Occurrence)`・
    // `(edges#(i).vertices#(2) as Item).matingOccurrences`
    // （ShapeItems.sysml）のように、KerMLの型キャスト式（`expr as Type`）
    // と、それに続く任意の式に対する後置`.member`アクセスを持つ（公式
    // コーパス6.sysmlファイル・20件超で使用）。`qualifiedName`は`.`区切りの
    // 識別子チェーンを常に貪欲に消費するため、裸の名前参照（`a.b.c`）は
    // `nameRefExpr`が担い、`memberAccessExpr`は`(expr as Type)`/関数呼び
    // 出し結果等、
    // qualifiedNameで表現できない式の後にのみ実際に使われる（曖昧性なし、
    // ANTLRの通常のprediction順で解決される）。`#()`と同様、メンバ
    // アクセスに準じる強い結合の後置演算子として扱う。
    | expression '.' member=simpleName                          # memberAccessExpr
    // `owner.metadata`（KerML の MetadataAccessExpression）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | expression '.' 'metadata'                                 # metadataAccessExpr
    // `subcomponents.totalMass.?{in p:>ISQ::mass; p >= minMass}`
    // （MassRollup.sysml、MassRollup2.sysml）のように、`.?{ ... }`という
    // OCL的selectフィルタ式が使われる（`.`直後の`?`が`memberAccessExpr`の
    // `member=simpleName`として解釈できず失敗していた）。`arrowLambdaExpr`
    // と同型のbody（`arrowLambdaBody`）を共有する（2026-08-29、730件
    // ベースライン154件エラー要因分析で発見）。
    | expression '.' '?' '{' arrowLambdaBody '}'                 # selectFilterExpr
    // `(vehicle_1, vehicle_1a).{in ref v:Vehicle; v.cylinders == 4}`・
    // `(all Vehicle).{in ref v:Vehicle; v.mass > 100}`（PathExpressions.sysml）
    // のように、'?'を伴わず'.'の直後に'{'を直接続けるselectフィルタ式も
    // ある（selectFilterExprと同型のbody。memberAccessExprの
    // `member=simpleName`は'{'をトークンとして受理できないため、この
    // 代替が必要。2026-09、参照実装比較レポートで発見）。
    | expression '.' '{' arrowLambdaBody '}'                     # dotBraceSelectExpr
    | expression 'as' typeRef=namespacePath                     # asCastExpr
    // `multicausations meta SysML::Usage;`（CauseAndEffect.sysml、4ファイル・
    // 7件）のように、KerMLの`meta`式（メタデータ型参照）を持つ。
    // `asCastExpr`と同型。
    | expression 'meta' typeRef=namespacePath                   # metaExpr
    // KerMLの矢印記法によるコレクション操作（`->`演算子）。公式コーパス
    // .sysmlファイルで実測11種類・7ファイルで使用。2つの形に大別される:
    // (1) 引数を丸括弧で渡す単純呼び出し（例:
    // `derivedRequirements->excludes(originalRequirement)`、
    // `seq->excludingAt(position)`）。(2) 波括弧のラムダ式風本体を渡す反復系
    // 演算（例: `basisDirections->forAll { in basisDirection :
    // VectorQuantityValue; ... }`）。`#()`と同様、メンバアクセスに準じる
    // 強い結合の後置演算子として扱い、indexExprの直後に置く。
    // `filter (as A).y->ControlFunctions::collect {in ref x; x};`
    // （MetadataUsage_Invalid.sysml）のように、演算子名が'::'修飾された
    // ライブラリ関数のフルパス参照を取ることがある（従来simpleName単一
    // セグメントのみだった。2026-09、参照実装比較レポートで発見）。
    // 引数は位置か名前（`xs->f(b = 1)`）のどちらかで、混ぜられない（参照実装で確認、2026-12-26）
    | expression '->' opName=namespacePath '(' (expression (',' expression)* | namedArgument (',' namedArgument)*)? ')'  # arrowCallExpr
    // `->ControlFunctions::forAll({in o; o istype Feature})`（本体を丸括弧で囲む形）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | expression '->' opName=namespacePath ( '{' arrowLambdaBody '}' | '(' '{' arrowLambdaBody '}' ')' )  # arrowLambdaExpr
    // `nums->reduce '+'`・`nums->reduce NumericalFunctions::max`（関数の名前を括弧無しで渡す形。KerML の
    // FunctionReferenceArgument）。名前の区切りは `::` だけで、`->reduce max.x` の `.x` は結果のメンバー
    // （参照実装で確認、2026-12-26）
    | expression '->' opName=namespacePath functionName          # arrowReferenceExpr
    // `Triangle::length^2 + Triangle::width^2`のように、`^`べき乗演算子が
    // 公式コーパス17ファイルで使われている（`s^-1`等の単位式が大半）。
    // 算術演算子より強く結合するため`mulDivExpr`より前に置く。
    // `(p_2 / p_1)**((gamma - 1) / gamma)`・`tpd_avg **(-3)`（Turbojet Stage
    // Analysis.sysml、VehicleModel_2_Simplified.sysml他計5ファイル）のように、
    // 物理量計算式では`^`と同じ意味の`**`も多用される（2026-08-29、730件
    // ベースライン154件エラー要因分析で発見）。
    | expression op=('^' | '**') expression                     # powerExpr
    | expression op=('*'|'/'|'%') expression                       # mulDivExpr
    | expression op=('+'|'-') expression                       # addSubExpr
    // `for i in 1..powerProfile->size()-1 { ... }`（10d-Dynamics
    // Analysis.sysml）のように、括弧無しの裸の範囲式`a..b`もある
    // （既存の`(a..b)`という括弧付き`rangeExpr`とは別に、加減算より弱く
    // 結合する位置に置くことで、右辺の`->size()-1`が先に`..`より強く
    // 結合してから範囲式全体を構成できるようにする。2026-08-29、
    // 連鎖的に発見）。
    | lower=expression '..' upper=expression                   # bareRangeExpr
    // `0 [m]`・`273.15 [K]`・`229835/900 [K]`（ShapeItems.sysml/SI.sysml/
    // USCustomaryUnits.sysml、4件）のように、数値リテラル（または算術式）に
    // 単位を角括弧で付与するquantity literal記法を持つ。単位は算術演算の
    // 結果全体に付与される（`229835/900 [K]`は`(229835/900) [K]`の意味）
    // ため、mulDivExpr/addSubExprより後（弱く結合する位置）に置く。
    // `num#(1) [mRef.mRefs#(1)]`（ISQSpaceTime.sysml）のように、角括弧内が
    // 単純なnamespacePathではなく`#()`インデックスアクセスを伴う式のことも
    // あるため、`unit`節の型は`namespacePath`ではなくより一般的な
    // `expression`にしてある。
    | expression '[' unit=expression ']'                        # quantityLiteralExpr
    | expression op=('<'|'>'|'<='|'>=') expression              # relationalExpr
    // KerMLの分類判定式（ClassificationExpression、`istype`/`hastype`）。
    // 例: `sys istype PowerProvider`（CalculationsPackage.sysml）、
    // `engine istype '6CylEngine'`（QUOTED_NAME型名）。優先順位階層の
    // 「EqualityExpression > ClassificationExpression >
    // RelationalExpression」（このファイル冒頭のコメント参照）に従い、
    // relationalExprとequalityExprの間（asCastExpr/metaExprと同型）に置く
    // （2026-08-28、730件回帰チェックで発見）。
    | expression op=('istype'|'hastype'|'@'|'@@') typeRef=namespacePath  # classificationExpr
    | expression op=('=='|'!='|'==='|'!==') expression                     # equalityExpr
    // `and`/`or`論理演算子（例: `assert constraint boundMatch { (isBound ==
    // mRef.isBound) or (not isBound and mRef.isBound) }`）。比較・等価
    // 演算子より結合が弱いためequalityExprの後に置く（`and`は`or`より
    // 結合が強い、一般的な優先順位）。`&`/`|`は`ShapeItems.sysml`/
    // `Items.sysml`にそれぞれ1件のみ実測（`and`/`or`の代替表記と見られる）。
    // 使用範囲が極めて狭いため新設のノード種別は起こさず、同じ`and`/`or`
    // の代替キーワードとして同一alt内に持つ。
    | expression op=('and' | '&') expression                    # logicalAndExpr
    | expression op='xor' expression                            # logicalXorExpr
    | expression op=('or' | '|') expression                     # logicalOrExpr
    // `implies`論理演算子（例: `allTrue(assumptions()) implies
    // allTrue(constraints())`）。`and`/`or`より結合が弱い（一般的な優先順位、
    // `or`の後に置く）。
    | expression op='implies' expression                        # impliesExpr
    // `(x as FeatureValue).value ?? "missing"`（KerML の NullCoalescingExpression。implies より弱い）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | expression op='??' expression                             # nullCoalesceExpr
    // KerMLの三項条件式（`cond ? a : b`記法ではなく`if cond ? then else
    // elseExpr`という`if`/`else`キーワードを伴う形。例: `if index == null
    // or index == size(domainValues)? null else if domainValues#(index) <
    // domainValues#(index+1)? Linear(...) else Linear(...);`のように、
    // elseExpr側に別のif式を再帰的に書くことでelse-if連鎖を表現する
    // （`elseExpr`が`expression`を再帰参照するため追加の規則無しで自動的に
    // チェーンできる）。他の二項演算子より結合が弱い最も緩い位置に置く
    // （`if`は既に`ifActionStmt`/`transitionStmt`のguard節で使用済みだが、
    // いずれも異なる文脈のため曖昧性は無い）。
    | 'if' cond=expression '?' thenExpr=expression 'else' elseExpr=expression  # conditionalExpr
    // `filter @Safety and (as Safety).isMandatory;`（Filtering
    // Example-1.sysml）のように、`asCastExpr`（`expr as Type`）の左辺を
    // 省略した「暗黙の対象をTypeとして扱う」短縮形`(as Type)`がある。
    // `as`キーワードは通常left-recursiveなasCastExprの中置演算子としてのみ
    // 現れ、新規expressionの先頭には来ないため、`'(' 'as'`で
    // parenExprと曖昧性なく判別できる（2026-08-29、730件ベースラインの
    // 154件エラー要因分析で発見）。
    | '(' 'as' typeRef=namespacePath ')'                        # implicitSubjectAsCastExpr
    | '(' expression ')'                                        # parenExpr
    // `(1..size(seq))->selectOne{...}`（Interfaces.sysml/
    // SampledFunctions.sysml/ShapeItems.sysml、6件）のように、`(a..b)`と
    // いう範囲式（`multiplicityBracket`の`..`とは別の、任意の式としての
    // 範囲）を持つ。`)`の直前が`..`で終わるか否かでparenExprと曖昧性なく
    // 区別される。
    | '(' lower=expression '..' upper=expression ')'            # rangeExpr
    // `("a", "b", )` のように末尾のカンマを許す（フォルダ単位のコーパスの sysmod・advent-of-sysml-v2。参照実装は構文エラーを出さない。2026-10-23）
    | '(' expression (',' expression)+ ','? ')'                 # sequenceExpr
    // `(a, )` は a と同じ（参照実装は構文エラーを出さない。2026-12-26）
    | '(' expression ',' ')'                                     # sequenceExpr
    // 空の列挙式`()`（例: `attribute :>> dimensions = ();`、
    // `MeasurementReferences.sysml`）。
    | '(' ')'                                                    # emptySequenceExpr
    // 関数呼び出し式（例: `size(x)`、`notEmpty(x)`、
    // `getDifference(input, stateSpace)`）。引数は`expression`を再帰的に
    // 使うため、入れ子の関数呼び出しも自動的に書ける。`qualifiedName`単体
    // （nameRefExpr）との曖昧性は、ANTLRが`(`の有無を先読みして解決するため
    // 問題ない。ラムダ式を渡す反復系演算子（`->forAll { ... }`等）は
    // arrowLambdaExprが対応する。
    // 呼び出し先は`qualifiedName`（`.`区切りのみ）ではなく`namespacePath`
    // （`::`区切りも可）を使う（例: `NumericalFunctions::isZero(x.num)`、
    // QuantityCalculations.sysml）。公式コーパス全体で`.`区切りの呼び出し先
    // （`a.b(...)`形）は0件のため、これによる既存動作への影響はない。
    // `tradeStudyObjective(selectedAlternative = a)`（TradeStudies.sysml）
    // のように、`new`式ではない通常の関数呼び出しも名前付き引数
    // （`name = expression`）を取ることがあるため、引数リストは
    // `expression`ではなく`newArgument`（位置引数・名前付き引数の両方に
    // 対応済み）を共有する。
    | namespacePath '(' (newArgument (',' newArgument)*)? ')'    # functionCallExpr
    // KerMLのインスタンス生成式（例: `new DimensionOneUnit()`、
    // `new RiskLevel(probability = LevelEnum::low)`）。引数は
    // `functionCallExpr`の位置引数とは異なり`name = expression`という
    // 名前付き引数のみ（公式コーパスで確認した3ファイル・5件すべてが
    // この形）。
    // `new Time::Clock()`（Local Clock Example.sysml）のように、new式の
    // 型参照は`::`修飾名を取ることもある（従来`qualifiedName`は`.`区切り
    // のみだったため`namespacePath`へ差し替える。2026-08-29、
    // add_newexpr_namespacepath_type対応中に発見）。
    | 'new' newType=namespacePath '(' (newArgument (',' newArgument)*)? ')'  # newExpr
    // `subject : Engine[1..*] = all engineChoice;`（10b-Trade-off Among
    // Alternative Configurations.sysml）のように、KerMLの`all <ref>`
    // コレクション選択式（指定した分類子の全インスタンスを選択）が式文法に
    // ない（2026-08-29、730件ベースラインの154件エラー要因分析で発見）。
    | 'all' target=namespacePath                                # allSelectionExpr
    | dottedName                                                # nameRefExpr
    // `::`修飾名による式（例: `MeasurementUnit::unitPowerFactors`、
    // `calcParameter`の値束縛`in x = MeasurementUnit::y;`で使用）。既存の
    // `qualifiedName`は`.`区切りのみのため、`::`区切りの`namespacePath`を
    // 別代替として持つ。単一IDの場合は先に書いた`nameRefExpr`が勝つ。
    | namespacePath                                             # namespacePathRefExpr
    // `filter @SysML::PartUsage or @SysML::PartDefinition;`（Views.sysml）の
    // `filterStmt`本体で使われる、メタデータ型への`@`参照式（分類判定の
    // 短縮記法。metadataUsageShorthand宣言文の`@Type { ... }`とは別に、
    // 式コンテキストでも同じ`@Type`表記が使われる。2026-08-28、730件
    // パース失敗の要因分析で発見）。
    | '@' typeRef=namespacePath                                 # metadataRefExpr
    | '{' arrowLambdaBody? '}'                                  # bodyExpr
    // `filter istype SysML::PortDefinition;`・`expose a::*[istype SysML::PortUsage];`（左辺を省いた分類判定。
    // 対象は暗黙の self）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
    | op=('istype'|'hastype') typeRef=namespacePath             # implicitClassificationExpr
    | literal                                                   # literalExpr
    ;

literal
    : INT_LITERAL
    | REAL_LITERAL
    | STRING_LITERAL
    | 'true'
    | 'false'
    ;

// `->forAll`/`->select`/`->collect`等の波括弧ラムダ式風本体。公式コーパス
// の実測パターン（`{ in basisDirection : VectorQuantityValue; expr }`、
// `{ in i; expr }`、`{ p2 : Point; expr }`（`in`省略）、`{ doc /* ... */
// in x; expr }`（docがパラメータ宣言の前に来る、TradeStudies.sysmlの
// minimize/maximize）を1つの規則で受理する。パラメータ名の直後に中括弧が
// 続く入れ子body形（`in ref a { doc ... } expr`、TradeStudies.sysml
// selectOne）は、当該ファイル自体が別の未対応構文で既にパース失敗して
// おりスコープ外。
// `alternatives->minimize { doc /* ... */ in x; eval(x) };`
// （TradeStudies.sysml minimize/maximize）の`doc /* ... */`は
// `bareDocComment`(キーワード無し)ではなく`doc`キーワード付きの
// `documentationStmt`であるため、`documentationStmt`も受理する
// （`bareDocComment*`のみでは`doc`キーワードが`extraneous input`となる）。
// `(1..numberOfBolts)->forAll { in i : Natural; private attribute lbcf =
// lugBolts#(i).coordinateFrame; private attribute trs : Type { ... };
// lbcf.transformation == trs }`（VehicleGeometryAndCoordinateFrames.sysml）・
// `->forAll {in i: Integer; private thisSample : Type = sc.samples#(i);
// private nextSample : Type = sc.samples#(i+1); StraightLineDynamicsEquations
// (...)}`（Vehicle Analysis Demo.sysml、`attribute`キーワード省略の
// featureUsage形）のように、最終結果式の前に複数のローカル宣言
// （attributeUsage/featureUsage、いずれもpartBodyElementに含まれる）を
// 並べることがある（従来lambdaParam直後は結果式のみだった。partBodyElement
// の各代替は末尾に`{...}`/`;`を必須とするため、それらを持たない裸の
// 結果式との曖昧性は生じない。2026-08-29、730件ベースライン154件エラー
// 要因分析で発見）。
arrowLambdaBody
    : (documentationStmt | bareDocComment)* lambdaParam? (documentationStmt | bareDocComment)* partBodyElement* expression
    ;

// `->selectOne {in ref a { doc ... } tradeStudyObjective(...)}`
// （TradeStudies.sysml）のように、lambdaParamは他のusage-keyword規則と
// 同様に`;`だけでなく`{ doc ... }`というbody形も取りうる。body形にする
// ことで、`arrowLambdaBody`の既存構造（`lambdaParam? ... expression`）が
// そのままparam直後の結果式も受理できる。
// `in p:>ISQ::mass;`（MassRollup.sysml、MassRollup2.sysml）のように、
// select filter式（`.?{ ... }`）のパラメータ型節は`:`だけでなく`:>`でも
// 書かれる（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
lambdaParam
    : 'in'? isRef='ref'? simpleName (relation=(':' | ':>') namespacePath)?
      ( '{' (documentationStmt | bareDocComment)* '}' | ';' )
    ;

// `new`式の名前付き引数（`probability = LevelEnum::low`）と、
// `new SamplePair(x, calculation(x))`（SampledFunctions.sysml）のような
// 位置引数（bare expression、カンマ区切り）の両方に対応する。
// `expression`規則には単項の`=`演算子が無い（等価演算子は`==`のみ）ため、
// `name = expr`という形は第1代替でのみ曖昧性なく解釈される。
namedArgument
    : simpleName '=' expression
    ;

newArgument
    : simpleName '=' expression
    | expression
    ;

// --- port def / port usage (8.2.2.12) ---------------------------------------
// 参照: SysML.xtext の `PortDefinition`（`DefinitionPrefix PortDefKeyword
// Definition`）と `PortUsage`（`OccurrenceUsagePrefix PortUsageKeyword Usage`）。
// どちらも body の形は part def/usage と同じ（`Definition`/`Usage`フラグメント
// 経由で `DefinitionBody`/`UsageBody` に帰着する）。
// ConjugatedPortDefinitionMember（暗黙の共役ポート）は未対応。
// `#service port def ServiceDiscovery { ... }`（AHFCoreLib.sysml）のような
// `#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
// `private port def C { ... }`（PartTest.sysml）のように、
// visibilityIndicatorが付くことがある（partDefと同型のギャップ。
// 2026-08-29、235件パース失敗の要因分析で発見）。
portDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? prefixMetadataAnnotation* 'port' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// partUsageと同じredefinition機能一式（visibility・ref・名前省略・型節
// 前後の:>/:>>節）に加え、bodyも持てる（`ref port :>> participant : Port
// [2..*] nonunique ordered { ... }`のように、実際にbodyを伴う形が公式
// 標準ライブラリに存在するため）。
// `port xxx : ~xxxx;`のように、型節が`~`接頭辞（共役ポート参照、KerMLの
// PortConjugation）を取りうる。linter.py側（_check_conjugated_port_typing）は
// 既にtype_nameが`~`始まりであることを前提に共役ポートの意味チェックを実装
// 済みだったため、文法側の対応が漏れていた。
// `port xxx[xx] : xxxx;`のように、多重度が型節より先（名前の直後）に来る
// 逆順もある（actionParameterのpreMult/postMultと同型の順序）ため、preMult/
// postMultという別ラベルで両方の位置を曖昧性なく共存させる。
// `variation port ...`/`variant port ...`（VehicleVariabilityModel.sysml/
// Variability.sysml）のように、Variability機能の先頭修飾子がここにも付く
// （2026-08-28、730件パース失敗の要因分析で発見）。
// `port two_port_def_types: pd1, pd2 { ... }`（PortUsage_Invalid.sysml）の
// ように、型節がカンマ区切りの複数型を取ることがある（calculationUsageと
// 同じ理由。2026-08-28、730件パース失敗の要因分析で発見）。
// `port controlPort : ~Domain::PodPort;`（MiningFrigate.sysml）のように、
// 共役（`~`）修飾型節が`::`修飾名を取ることがある（従来は単一segment
// のIDのみで、namespacePathへの全面置換漏れだった。2026-08-29、235件
// パース失敗の要因分析で発見）。
// `port leftWheelToRoadPort :> wheelToRoadPort = wheelToRoadPort#(1);`
// （2a-Parts Interconnection.sysml）・`port fuelCmdPort:>>fuelCmdPort=
// vehicle_1.fuelCmdPort;`（VehicleModel_2_Simplified.sysml）のように、
// attributeUsageと同様、redefine節（`:>`/`:>>`等）の後に`= value`で
// 値代入できる（従来portUsageには移植されていなかった。2026-08-29、
// 730件ベースライン154件エラー要因分析で発見）。
// `port acPowerPortFw ::> acPowerPort[0];`のように、pre/postKindは
// `::>`とそのtextual形`references`（ReferenceSubsetting）も取る。featureUsage/
// attributeUsageには既にあり、portUsageだけ漏れていた（参照実装で0件を確認。
// 2026-09-25、Viewerで報告）。
portUsage
    : isThen='then'? visibilityIndicator? variability='variant'? isDerived='derived'? (variability='variation' | isAbstract='abstract')? isConstant='constant'? isRef='ref'? isIndividual='individual'? prefixMetadataAnnotation* 'port' simpleName?
      // `port boundPort : SignalPort = sourcePort;`（型の後の値）（3 つ目の held-out。参照実装は構文エラーを出さない。2026-11-05）
      featureTail
      ( partBody | ';' )
    ;

// --- import (8.2.2.3) --------------------------------------------------------
// 参照: KerML.xtext の `Import`（`(MembershipImport | NamespaceImport)
// RelationshipBody`）。`ImportedNamespace` は `QualifiedName '::' '*'`、
// `ImportedMembership` は `QualifiedName` のみ。どちらも KerML の
// qualified name は `::` 区切り（`.` 区切りの feature chain とは別概念）
// なので、connect/flow で使っている qualifiedName（`.`区切り）とは
// 別の namespacePath（`::`区切り）を用意する。
// visibility indicator（'private import ...;' 等）に対応する。'all'、
// '{ }' 形の RelationshipBody は未対応。
// 再帰ワイルドカード`::**`（パッケージ自身に加えその配下の入れ子パッケージの
// メンバまでインポートする形）に対応する（2026-08-28、730件パース失敗の
// 要因分析で発見。`**`は元々レキサー上`*`トークン2つの並びとして扱われて
// いたが、2026-08-29に`**`べき乗演算子（powerExpr）を追加したことで単一の
// `**`トークンとしてレキシングされるようになったため、どちらの形でも
// 受理できるよう`'*' '*'? | '**'`に変更した）。
// `Pkg211::*::**;`（ImportTest.sysml）のように、ワイルドカード段が複数
// 連なる多段形もある（`('::' (...))*`で0回以上に一般化）。
// `public import vehicle::**[@Safety and (as Safety).isMandatory];`
// （Filtering Example-2.sysml）のように、ワイルドカードの直後に
// ブラケット付きインラインフィルタ式（`@Type`メタデータ参照式・
// `and`/`or`論理結合）が続くこともある（2026-08-29、730件ベースラインの
// 154件エラー要因分析で発見）。
// `public import all P2::*;`（PrivateImportTest.sysml）のように、`import`
// 直後に`all`修飾子（`private import`による可視性制限を上書きする）が
// 付くことがある（2026-08-29、730件ベースライン154件エラー要因分析で
// 発見）。
// `private import ScalarValues::Integer { doc /* ... */ }`
// （15_10-Primitive Data Types.sysml）・`private import Definitions::*
// { /* ... */ }`（1a-Parts Tree.sysml、`doc`キーワード無しの裸コメント）
// のように、`;`終端だけでなくdocコメントのみのbody形も持ちうる
// （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
importStmt
    : visibilityIndicator? 'import' isAll='all'? namespacePath ('::' ('*' '*'? | '**'))* ('[' filterExpr=expression ']')?
      ( '{' (documentationStmt | bareDocComment)* '}' | ';' )
    ;

visibilityIndicator
    : 'public' | 'private' | 'protected'
    ;

// `DataFunctions::'*'`のように、`::`修飾名の各セグメントはIDだけでなく
// QUOTED_NAME（演算子名の引用形、例: `'*'`/`'/'`/`'**'`/`'^'`）も取りうる
// （公式コーパスで25件、うち24件がinheritanceClauseの基底型）。
// qualifiedName（`.`区切り）が既にID|QUOTED_NAMEの混在を許しているのと
// 同じ形にする。
// `'participant'`は`participantMember`（interactionDef本体専用のsequence
// diagram記法）のリテラルキーワードとして予約されているため、レキサーが
// 常にこのキーワードトークンとして解釈し、`namespacePath`（ID|QUOTED_NAME）
// の一部としては使えない。KerMLの基礎feature`participant`（あらゆる
// connectionが持つ暗黙のend）を通常の識別子として参照する実例が公式
// コーパスに存在するため（`ref requirement originalRequirement[1] :>>
// originalRequirements :> participant { ... }`、
// DerivationConnections.sysml）、`namespacePath`のセグメントとして
// `'participant'`も受理する。
// `ref :>> outgoingTransfersFromSelf :> interfacingPorts.
// incomingTransfersToSelf { ... }`（Ports.sysml）のように、redefine対象等
// のnamespacePathが`.`区切りを取ることもある（公式コーパス全体で本1件の
// み）。namespacePathは30箇所から参照されているため、影響範囲を絞るべく、
// 既存の`::`区切りはそのままに区切り文字として`.`も追加で受理する
// （実コーパスで他の29箇所が`.`を含む例は無いため、既存の解釈は
// 変わらない）。
// `redefines type subsets Metadata::metadataItems;`（SysML.sysml、2件）
// のように、予約キーワード`type`がredefine対象（型参照位置）として
// 使われることがある。宣言名（simpleName）としての`type`とは別に、
// 型参照位置（namespacePath）でも`participant`と同じ考え方でセグメント
// 代替に含める。
// `part a2: $::Definitions::A;`・`part a4 :> $::Parts::parts;`
// （GlobalQualification.sysml、公式xpectテスト）のように、KerML/SysML v2の
// GlobalQualification（'$'をルートスコープへの絶対修飾子とする名前修飾
// 構文）がある。'$'を先頭segmentの代替として扱い、以降は既存の`::`区切り
// 規則をそのまま使う（出力テキストにも`$`をそのまま含める。2026-09、
// 参照実装比較レポートで発見）。
namespacePath
    : ('$' | ID | QUOTED_NAME | 'participant' | 'type' | 'interaction') (('::' | '.') (ID | QUOTED_NAME | 'participant' | 'type' | 'interaction'))*
    ;

// `->reduce P::f` の `P::f`。`.` は含まない
functionName
    : ('$' '::')? (ID | QUOTED_NAME | 'participant' | 'type' | 'interaction') ('::' (ID | QUOTED_NAME | 'participant' | 'type' | 'interaction'))*
    ;

// part/port usageのredefine/subsets対象は`SpatialItem::localClock`のように
// `::`修飾名で書かれることが多いため、attributeUsageで使った
// qualifiedNameList（`.`区切りのみ）ではなくnamespacePathのカンマ区切り
// リストを使う。
namespacePathList
    : namespacePath (',' namespacePath)*
    ;

// --- expose (8.2.2.3) --------------------------------------------------------
// 参照: KerML.xtext の `expose_stmt: KW_EXPOSE qualified_id ";"`。
// importと同様、namespacePath（`::`区切り）と再帰ワイルドカード`::**`を含む
// ワイルドカードに対応する（2026-08-28、importStmtと同じ理由で追加）。
// exposeノードは{"type":"special_stmt","children":[{"type":
// "expose",...}]}という入れ子で返す。
// `expose vehicle::*::**;`・`expose SystemModel::vehicle::**[@SysML::PartUsage];`
// （11b-Safety and Security Feature Views.sysml、11a-View-Viewpoint.sysml）
// のように、importStmtと同じく多段ワイルドカード・ブラケット付き
// インラインフィルタ式に対応する（2026-08-29、730件ベースラインの154件
// エラー要因分析で発見）。importStmtと同じ理由で`'*' '*'? | '**'`の
// いずれも受理する（`**`べき乗演算子追加によるレキシング変化への対応）。
exposeStmt
    : 'expose' namespacePath ('::' ('*' '*'? | '**'))* ('[' filterExpr=expression ']')? ';'
    ;

// `filter @SysML::PartUsage or @SysML::PartDefinition or
// @SysML::PortUsage or @SysML::PortDefinition;`（Views.sysml）のように、
// view/viewpoint本体で表示対象を絞り込むfilter文が、`exposeStmt`と同じ
// view本体（partBodyElement経由）で使われる。対象は`@Type`メタデータ
// 参照式の論理式（`metadataRefExpr`、2026-08-28、730件パース失敗の
// 要因分析で発見）。
filterStmt
    : 'filter' expression ';'
    ;

// --- interface def (8.2.2.14) -------------------------------------------------
// 参照: SysML.xtext の `InterfaceDefinition`。公式文法では body は
// `InterfaceBody`（`end` メンバーが第一級市民の専用構造）で、part def等の
// 汎用 DefinitionBody とは異なる。ここでは `end` メンバーは未対応で、
// part def と同じ body（partBodyElement）を暫定的に流用する簡略形のみ実装。
interfaceDef
    : visibilityIndicator? (variability='variation' | isAbstract='abstract')? isIndividual='individual'? prefixMetadataAnnotation* 'interface' 'def' simpleName? inheritanceClause? ( partBody | ';' )
    ;

// --- 単一引用符名 (Name: ID | UNRESTRICTED_NAME) --------------------------------
// 参照: KerMLExpressions.xtext の `terminal UNRESTRICTED_NAME` と `Name: ID |
// UNRESTRICTED_NAME`。スペースを含む名前（`'Coffee Brewing Sequence'`等）を
// 宣言名として使えるようにする。現時点では「宣言される名前」の位置にのみ適用し、
// 型参照（`: TypeName` の右辺）や qualifiedName/namespacePath には未適用
// （実サンプルでの必要性が確認できていないため）。
// `attribute type : String[0..1] { ... }`（ImageMetadata.sysml）のように、
// 予約キーワード`type`（`typeDef`専用）を宣言名として使う実例もある
// （公式コーパス全体で本1件のみ）。`typeDef`は常に`'type' 'def'`という
// 並びのみを取るため、宣言名の位置に`'type'`を許しても曖昧性は生じない
// （`namespacePath`の`'participant'`と同じ考え方）。
// KerML の Identification（`('<' shortName '>')? name?`）。短い名前は規則ごとに足していた
// （part def・requirement など一部だけ）が、3 つ目の held-out（公開リポジトリ）では
// `item <'DS-GCS-CRED'> credentials`・`enum <S> 'spoofing'`・`assert constraint <'C-1'> c`・
// `flow <'DF-01'> f of T` などほぼすべての種類で使われていたので、宣言名そのものに持たせる
// （短い名前だけの宣言 `part <p1>;` も KerML では正しい）。名前の文字列は
// `_simple_name_text`、短い名前は visit() が `shortName` に入れる（2026-11-05）。
simpleName
    : ('<' shortName=(ID | QUOTED_NAME) '>')? (ID | QUOTED_NAME | 'type')
    | '<' shortName=(ID | QUOTED_NAME) '>'
    ;

// --- レキサー ----------------------------------------------------------------

ID
    : [a-zA-Z_][a-zA-Z_0-9]*
    ;

QUOTED_NAME
    : '\'' (~['\\\r\n] | '\\' .)* '\''
    ;

// 参照: KerMLExpressions.xtext の terminal DECIMAL_VALUE / RealValue / STRING_VALUE。
// `1E-24`・`4.046873E+03`・`1.66053906660e-27`（SI.sysml/SIPrefixes.sysml/
// USCustomaryUnits.sysml/MeasurementReferences.sysml、4ファイル・118件）の
// ような指数表記（仮数部+E/e+符号任意+指数部）にも対応するため、指数部を
// 任意の末尾として両トークンに持たせる（最長一致によりANTLRが自動的に
// 指数部込みで消費するため曖昧性は生じない）。
// `attribute fuelEfficiency redefines fuelEfficiency=.6;`・`:>>Vehicle::position=.98 [m];`
// （SysML v2 Spec Annex A SimpleVehicleModel.sysml:1173,1182,1260,1277,1280,1294）の
// ように、整数部を省いた小数リテラルもある。整数部を `[0-9]*` にして受理する
// （2026-09-04、比較レポートv2 §v2-6 G4。参照実装は同ファイル全体に対して
// 診断0件＝この記法を受理する）。
//
// 範囲式との衝突は起きない: `1..2` の `..` は暗黙リテラルトークンとして
// REAL_LITERAL より優先され、かつ位置`..2`で REAL_LITERAL を試しても
// `[0-9]*`（空）→`'.'`→`[0-9]+` が2文字目の`.`で失敗するため、`..` が
// 単独トークンとして正しく切り出される。`x.y` も同様に `[0-9]+` が失敗する。
REAL_LITERAL
    : [0-9]* '.' [0-9]+ ([eE] [+-]? [0-9]+)?
    ;

INT_LITERAL
    : [0-9]+ ([eE] [+-]? [0-9]+)?
    ;

STRING_LITERAL
    // 改行を含む文字列（sysmod の `attribute perform_prompt : String = "...（複数行）...";`）。
    // 参照実装は受け付ける（held-out、2026-10-16）
    : '"' (~["\\] | '\\' .)* '"'
    ;

// doc の本体専用トークン。一般的なブロックコメントのスキップとしては未対応。
DOC_COMMENT
    : '/*' .*? '*/'
    ;

WS
    : [ \t\r\n]+ -> skip
    ;

// `//`の直後に`*`が続く形（`//* ... */`）は、公式xpectフィクスチャの
// 複数行アノテーション規約（`//* XPECT errors --- "..." --- */`、
// Connector_Invalid.sysml等）だけでなく、公式トレーニング例の省略記号
// （`attribute cityScenario : WayPoint[*] = ( //* ... */ );`、
// Analysis Case Usage Example.sysml:10-11）にも使われる。
//
// 参照実装(jar 0.61.0)に問い合わせて確認した挙動（2026-09-04）:
//   - `//* ... */`（同一行で閉じ、後続にコードがある）→ 受理。つまり
//     `*/`までがコメントで、その後ろのコードは生きている。
//   - `//* ...`（`*/`が無い）→ 受理。行コメントとして扱われる。
//   - `/* ... */` を式の中に置く形 → **拒否**。SysML v2では`/* */`は
//     doc/comment本体のトークン（下のDOC_COMMENT）であり、読み飛ばされる
//     コメントではない。ローカルの設計と一致している。
// つまり`//*`は「閉じ`*/`があればブロック、無ければ行コメント」。
//
// 【2026-09-04修正】以前ここには「ANTLRは最長一致を優先するため、`*/`が
// 実在すれば自然にブロック側が選ばれる」と書いてあったが**誤り**だった。
// `//* ... */ );` のように同一行で閉じて後続にコードがある場合、
// `LINE_COMMENT`（行末までの13文字）の方が`//* ... */`（10文字）より
// 長いため、最長一致で行コメントが勝って`);`まで飲み込んでしまう。
// 実際にAnalysis Case Usage Example.sysmlが2箇所でこれに当たり、
// 閉じ括弧が消えて次行の`attribute`でパースエラーになっていた
// （比較レポートv2 §v2-4 E2）。
//
// 対策として、行コメント側の`//*`分岐が`*/`を跨がないようにする。
// これで同一行に`*/`があるときはブロック側が必ず長くなり、無いときは
// 行コメント側が行末まで取れる。コーパス730件の`//*`出現34箇所
// （複数行32・同一行閉じ2・閉じ無し0）すべてで期待どおりに振る舞う。
SLASH_STAR_BLOCK_COMMENT
    : '//*' .*? '*/' -> skip
    ;

// 本文は3通り: (a) `//`直後が`*`以外の通常の行コメント、(b) `//*`で始まり
// 同一行に閉じ`*/`が無い行コメント、(c) 本文が空の`//`単独。(b)の
// `'*' ~[/\r\n]` により`*/`の直前で必ず停止するので、`*/`があるときは
// 上のSLASH_STAR_BLOCK_COMMENTの方が長くなり、最長一致でそちらが選ばれる。
// `-> skip`はルール末尾に1つだけ置く（代替ごとに付けると再生成が
// 「cannot create implicit token for string literal in non-combined grammar」で
// 失敗する。2026-09-04に実際に踏んだ）。
LINE_COMMENT
    : '//' ( ~[*\r\n] ~[\r\n]* | '*' (~[*\r\n] | '*' ~[/\r\n])* )? -> skip
    ;
