# SysML v2 の書き方の手引き

LLM が書いた初稿に多い誤りと、正しい書き方。末尾の見本は、参照実装（Pilot 0.63.1）でエラーが無いことを確かめてある。

## ファイルとパッケージ

1. 1 ファイルに 1 つの最上位のパッケージ。名前に標準ライブラリと同じもの（Parts、Items、Ports、Requirements、Actions、States など）を使わない。
2. import には必ず可視性を付ける: `private import X::*;`。`import X::*;` は構文エラーになり、そこから後ろが読まれない。
3. import はファイルごとに書く（伝播しない）。`Real`・`Integer`・`Boolean`・`String` は `ScalarValues`、`MassValue` などの量の型は `ISQ`、単位は `SI`。
4. 知らない型・単位の名前は推測せず `lookup_sysml_name` で確かめる。単位は `12 [kg]`。無い単位は式で書く（`[W*h]`、`[kg/m^3]`、`[J/(kg*K)]`）か、ある単位に換算する（bar は無いので `900000 [Pa]`）。
   温度は `CelsiusTemperatureValue = 100 ['°C']`、温度差は `TemperatureDifferenceValue = 80 [K]`。

## 構造と接続

5. 先に `part def`・`port def`・`item def` を書き、使用（`part x : X;`）はそれで型付けする。使用の種類と型の種類をそろえる（part は part def、port は port def）。
6. 継承した属性に値を与えるときは `attribute :>> mass = 12 [kg];`。下位で変える代表値は `default`。
7. ポートの向きは `port def` の中の `in item` / `out item` で書く。相手側のポートの型は共役 `~P`。`~` は使用の型にだけ書く。
8. 接続は `interface x : I connect a.p to b.q;`。`interface def` には `end` を 2 つ書く（`end source : P; end sink : ~P;`）。双方向なら、ポートに `in` と `out` を両方書き、`flow` を向きごとに 1 つずつ書く。
9. 部品・アクションの中は `.` でたどる（`pump.motor`）。`::` はパッケージと定義のメンバーだけ。
10. 外部とは、システムの部品定義に置いた境界のポートをつなぎ、内部へは `bind 境界のポート = 部品.ポート;` で渡す。内部の部品のポートに外から直接つながない。

## 振る舞い

11. アクションは `action def` に `in` / `out` を書く。順序は `first start; then action a : A; then action b : B; then done;`。
    使用の中で一部の入力だけに値を与えるときは、その前の入力も順に再宣言する（`in item :>> soil; in attribute :>> threshold = 0.3;`）。
    パラメータは位置でも対応するので、途中だけを書くと 1 つ目の入力の再定義とみなされて型のエラーになる。
12. フローの端は `アクション.パラメータ`（`flow a.x to b.y;`）。自分自身のパラメータとは `bind water = deliver.water;` でつなぐ。
13. 部品への割り当ては `perform action supply : SupplyWater;`（`action` を書く）。全体のアクションの 1 つの段階を受け持つなら、使用を参照して `perform transport.plan;`（`action transport : Transport;` がパッケージの直下にあるとき）。
14. 状態は `state def S { entry; then idle; state idle; ... }`。遷移は `transition t first A accept 信号 if 条件 do 効果 then B;` の 1 文（要らない句は省く）。信号は `item def`。`event def`・`state machine` は無い。
15. 状態機械の入力は `exhibit state s : S { in attribute :>> level = sensor.level; }` で部品の属性と結ぶ。
16. 計算は `calc def C { in a : Real; return : Real = a * 2.0; }`。式だけを最後に書くときは `;` を付けない。

## 要求と検証

17. 要求は `requirement def` に `subject`（先頭）・属性・`require constraint { 式 }`（式の末尾に `;` を付けない）。ID は使用の短い名前 `requirement <'R-001'> r : R { ... }`。
18. 充足は `satisfy 要求の使用 by 設計のパス;`。
19. 検証は `verification def V { subject x : X; objective { verify r; } ... }`。`verify` は objective の直下だけ。判定は `return verdict : VerdictKind = PassIf(x.mass <= r.massLimit);`（`VerificationCases` を import）と要求の属性と比べ、値を書き直さない。設計への適用は `verification t : V { subject x = 設計のパス; }`。

## 名前

20. 予約語（state、event、message、flow、frame、filter、decide、merge、fork、join、send、accept、assign、loop、end、entry、exit、first、then、include、view、render、verify、subject、actor、case、use、return、snapshot、metadata など）と、継承する名前（start、done、result、self）を名前にしない。
21. 比較は `==`、論理は `and` / `or` / `not`。

## 見本（4 ファイル）

### PumpDefs.sysml

```sysml
package PumpDefs {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    item def Water;
    item def StartSignal;

    port def WaterPort {
        out item water : Water;
    }
    port def CommandPort {
        in item command : StartSignal;
    }
    interface def WaterInterface {
        end source : WaterPort;
        end sink : ~WaterPort;
        flow source.water to sink.water;
    }

    part def Tank {
        attribute capacity : VolumeValue;
        port outlet : WaterPort;
    }
    part def Motor {
        attribute ratedPower : PowerValue;
        port command : CommandPort;
    }
    part def Sensor {
        attribute level : Real;
    }

    calc def FillTime {
        in volume : Real;
        in rate : Real;
        return : Real = volume / rate;
    }
}
```

### PumpBehavior.sysml

```sysml
package PumpBehavior {
    private import ScalarValues::*;
    private import PumpDefs::*;

    action def Prime {
        in item command : StartSignal;
        out attribute ready : Boolean;
    }
    action def Deliver {
        in attribute ready : Boolean;
        out item water : Water;
    }
    action def SupplyWater {
        in item command : StartSignal;
        out item water : Water;

        first start;
        then action prime : Prime {
            in item :>> command = SupplyWater::command;
        }
        then action deliver : Deliver;
        then done;

        flow prime.ready to deliver.ready;
        bind water = deliver.water;
    }

    state def PumpStates {
        in attribute level : Real;
        attribute lowLevel : Real default 0.1;

        entry; then idle;
        state idle;
        state running;
        transition startUp first idle accept StartSignal then running;
        transition runDry first running if level < lowLevel then idle;
    }
}
```

### PumpStructure.sysml

```sysml
package PumpStructure {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import PumpDefs::*;
    private import PumpBehavior::*;

    part def Pump {
        attribute mass : MassValue default 12 [kg];
        attribute fillTime : Real = FillTime(20.0, 0.5);
        port inlet : ~WaterPort;
        port control : CommandPort;

        part motor : Motor {
            attribute :>> ratedPower = 750 [W];
        }
        part sensor : Sensor {
            attribute :>> level = 0.8;
        }
        bind control = motor.command;

        perform action supply : SupplyWater;
        exhibit state modes : PumpStates {
            in attribute :>> level = sensor.level;
        }
    }

    part plant {
        part tank : Tank;
        part pump : Pump;
        interface supplyLine : WaterInterface connect tank.outlet to pump.inlet;
    }
}
```

### PumpRequirements.sysml

```sysml
package PumpRequirements {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import VerificationCases::*;
    private import PumpStructure::*;

    requirement def MassRequirement {
        doc /* ポンプの質量は上限以下とする。 */
        subject pump : Pump;
        attribute massLimit : MassValue;
        require constraint { pump.mass <= massLimit }
    }
    requirement <'R-001'> pumpMass : MassRequirement {
        subject pump : Pump;
        attribute :>> massLimit = 15 [kg];
    }
    satisfy pumpMass by plant.pump;

    verification def PumpMassTest {
        subject pump : Pump;
        objective {
            verify pumpMass;
        }
        return verdict : VerdictKind = PassIf(pump.mass <= pumpMass.massLimit);
    }
    verification pumpMassTest : PumpMassTest {
        subject pump = plant.pump;
    }
}
```
