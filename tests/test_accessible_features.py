"""届かない feature への参照（`Must be an accessible feature (use dot notation for nesting)`）。

どの例も、Pilot 0.63.1 が同じ数の誤りを出すことを 1 件ずつ確かめた（2026-12-27）。参照実装が構文エラーに
しない書き方（`connect a to Q::x;`・`assert Q::c;`・`variant Q::v;` など）を含む。規則の説明は
scope_resolver.inaccessible_features の docstring。
"""

import pytest

from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

MESSAGE = "Must be an accessible feature (use dot notation for nesting)"


@pytest.mark.parametrize("members, count", [
    ("part def D { action x; } part def H { perform D::x; }", 1),
    ("part def D { action x; } part def H { event D::x; }", 1),
    ("part def D { state s; } part def H { exhibit D::s; }", 1),
    ("part def D { use case uc; } part def H { include D::uc; }", 1),
    ("part def D { use case uc; } use case def H { include D::uc; }", 1),
    ("part def D { constraint c; } part def H { assert D::c; }", 1),
    ("part def D { constraint c; } part def H { assert not D::c; }", 1),
    ("part def D { constraint c; } requirement def H { require D::c; }", 1),
    ("part def D { constraint c; } requirement def H { assume D::c; }", 1),
    ("part def D { requirement r; } part def H { satisfy D::r; }", 1),
    ("part def D { requirement r; } part h; part def H { satisfy D::r by h; }", 1),
    ("part def D { requirement r; } verification def H { objective { verify D::r; } }", 1),
    ("part def D { concern c; } requirement def H { frame D::c; }", 1),
    ("part def D { rendering r; } view def H { render D::r; }", 1),
    ("part def D { action x; } state def H { do D::x; }", 1),
    ("part def D { action x; } state def H { entry D::x; }", 1),
    ("part def D { action x; } state def H { exit D::x; }", 1),
    ("part def D { action x; } state def H { state s { do D::x; } }", 1),
    ("part def D { action x; } state def H { state a; state b; transition first a do D::x then b; }", 1),
    ("part d { action x; } part def H { perform d::x; }", 1),
    ("part d { action x; } part def H { event d::x; }", 1),
    ("part d { constraint c; } part def H { assert d::c; }", 1),
    ("part d { action x; } state def H { do d::x; }", 1),
    ("part d { action x; } part h { perform d::x; }", 1),
    ("part d { action x; } part h { perform d.x; }", 0),
    ("part def D { action x; perform D::x; }", 0),
    ("part def D { action x; part h { perform D::x; } }", 0),
    ("part def D { action x; part h { event D::x; } }", 0),
    ("part def D { action x; part def I { perform D::x; } }", 1),
    ("part def D { action x; part def I { event D::x; } }", 1),
    ("part def D { action x; } part def H :> D { perform D::x; }", 0),
    ("part def D { action x; } part def H :> D { event D::x; }", 0),
    ("part def D { constraint c; } part def H :> D { assert D::c; }", 0),
    ("part def D { action x; } part h : D { perform D::x; }", 0),
    ("part def D { action x; } part h : D { part k { perform D::x; } }", 0),
    ("part def D { action x; } perform D::x;", 1),
    ("part def D { action x; } event D::x;", 1),
    ("part def D { constraint c; } assert D::c;", 1),
    ("part def D { requirement r; } satisfy D::r;", 1),
    ("part def D { action x { action y; } } part def H { perform D::x.y; }", 1),
    ("part def D { action x { action y; } } part def H { event D::x.y; }", 1),
    ("package Q { action x; } part def H { perform Q::x; event Q::x; }", 0),
    ("package Q { part def D { action x; } } part def H { perform Q::D::x; event Q::D::x; }", 2),
    ("package Q { action a { action x; } } part def H { perform Q::a::x; event Q::a::x; }", 2),
    ("part def D { action x; } part def H { private import D::*; perform x; event x; }", 1),
    ("part def D { action x; } part def H { private import D::x; perform x; }", 1),
    ("part def D { action x; part def I { perform x; event x; } }", 1),
    ("part def D { constraint c; part def I { assert c; } }", 1),
    ("part def D { action x; state def I { do x; } }", 1),
    ("part def D { state s; part def I { exhibit s; } }", 1),
    ("part def D { requirement r; part def I { satisfy r; } }", 1),
    ("part d { action x; part def I { perform x; } }", 1),
    ("part d { action x; part i { perform x; event x; } }", 0),
    ("enum def E { enum a; } part def H { attribute q : E = E::a; }", 0),
    ("part def D { part v; } variation part def V { variant D::v; }", 1),
    ("part def D { part p; } part def H { variation part q { variant D::p; } }", 1),
    ("part x; package Q { part x; } connection c connect x to Q::x;", 0),
    ("part def D { part p; } part x; connection c connect x to D::p;", 1),
    ("part def D { part p; } part def H { part x; connection c connect x to D::p; }", 1),
    ("action a; package Q { action a; } action def A { first Q::a then a; }", 0),
    ("action a; package Q { action a; } action def A { first a then Q::a; }", 0),
    ("part def D { action x; part def I { event x; } }", 1),
    ("part def D { action x; part def I { part k { event x; } } }", 1),
    ("part def D { action x; part def I { part k { perform x; } } }", 1),
    ("part def D { part g; part def I { part c :> g; } }", 1),
    ("part def D { part g; part def I { part c ::> g; } }", 1),
    ("part def D { part g; part def I { part c :>> g; } }", 1),
    ("part def D { part g; part def I { ref c = g; } }", 1),
    ("part def D { part g; part def I { part a; connect g to a; } }", 1),
    ("part def D { part g; part def I { part a; allocate g to a; } }", 1),
    ("part def D { part g; } part def I { private import D::*; part c :> g; }", 1),
    ("part def D { part g; } part def I { private import D::*; part c ::> g; }", 1),
    ("part def D { part g; } part def I { private import D::*; ref c = g; }", 1),
    ("part def D { part g; } part def I { private import D::g; ref c = g; }", 1),
    ("part def D { part g; } part def I { private import D::*; bind g = g; }", 2),
    ("part def D { part g; } part def I { private import D::*; part a; connect g to a; }", 1),
    ("part def D { part g; } part def I { private import D::*; part a; first g then a; }", 1),
    ("part def D { part g; } private import D::*; part c :> g;", 1),
    ("part def D { part g; } private import D::*; ref c = g;", 1),
    ("part def D { action g; } private import D::*; perform g;", 1),
    ("part d { action g; } private import d::*; perform g;", 1),
    ("part d { part g; } private import d::*; part c :> g;", 1),
    ("part d { part g; } part def I { private import d::*; ref c = g; }", 1),
    ("part def D { action g; } package R { private import D::*; } private import R::*; perform g;", 0),
    ("part def D { action g; } package R { public import D::*; } private import R::*; perform g;", 1),
    ("part def D { action g; alias h for g; part def I { perform h; } }", 1),
    ("part def D { action g; } alias h for D::g; perform h;", 1),
    ("part def D { action g; } alias h for D::g; ref c = h;", 1),
    ("part def D { action g; } alias h for D::g; part c :> h;", 1),
    ("part def D { action g; } part def E :> D { part def I { perform g; } }", 1),
    ("part def D { action g; } part e : D { part def I { perform g; } }", 1),
    ("part def D { action g; part def I :> D { perform g; } }", 0),
    ("part def D { action g; part def I :> D { event D::g; } }", 0),
    ("part def D { state s; part def I { event s; } }", 1),
    ("part def D { requirement r; verification def V { objective { verify r; } } }", 1),
    ("part def D { concern r; requirement def V { frame r; } }", 1),
    ("part def D { concern r; requirement def V { frame concern c :> r; } }", 1),
    ("part def D { constraint r; requirement def V { require r; } }", 1),
    ("part def D { constraint r; requirement def V { assume r; } }", 1),
    ("part def D { constraint r; constraint def V { assert r; } }", 1),
    ("part def D { use case u; use case def V { include u; } }", 1),
    ("part def D { rendering r; view def V { render r; } }", 1),
    ("part def D { action x; state def I { entry x; } }", 1),
    ("part def D { action x; state def I { exit x; } }", 1),
    ("part def D { action x; state def I { state s { do x; } } }", 1),
    ("part def D { action x; state def I { state a; state b; transition first a do x then b; } }", 1),
    ("part def D { action x; state i { do x; } }", 0),
    ("part def D { action x; action def I { perform x; } }", 1),
    ("part def D { action x; action def I { perform x.y; } }", 1),
    ("part def D { action x { action y; } action def I { perform x.y; } }", 1),
    ("part def D { action x { action y; } action def I { event x.y; } }", 1),
    ("part def D { part v; variation part def V { variant v; } }", 1),
    ("part def D { part v; variation part q { variant v; } }", 0),
    ("part def D { action x; } action def A { first D::x; }", 0),
    ("part def D { action x; } action def A { action b; first D::x then b; }", 1),
    ("part def D { action x; } action def A { action b; first b; then D::x; }", 1),
    ("part def D { action x; } action def A { action b; first b if true then D::x; }", 1),
    ("part def D { state x; } state def A { entry; then D::x; }", 1),
    ("part def D { state x; } state def A { state b; transition first D::x then b; }", 0),
    ("part def D { state x; } state def A { state b; transition first b then D::x; }", 1),
    ("part def D { action x; action def A { action b; first x then b; } }", 1),
    ("part def D { state x; state def A { state b; transition first b then x; } }", 1),
    ("part def D { action x; action def A { action b; first b; then x; } }", 1),
    ("part def D { part g; view v { expose D::g; } }", 0),
    ("part def D { part g; view def V { filter true; } } view w { expose D::g; }", 0),
    ("part def D { attribute u; attribute def A { attribute w = u; } }", 1),
    ("part def D { part p; } part a { part b; } part def H { part c :> a::b; }", 1),
    ("part def D { part p; } part def H { part c subsets D::p; part e references D::p; part f redefines "
     "D::p; }", 3),
    ("part def D { part p; } dependency from D::p to D;", 0),
    ("part def D { part p; } comment about D::p /* x */", 0),
    ("metadata def M { attribute m; } part def D { part p; } part def H { #M part c; @M { m = D::p; } }", 1),
    ("part def D { action x; } action def A { for i in D::x { } }", 1),
    ("part def D { action x; } action def A { action b { in y = D::x; } }", 1),
    ("part def D { attribute x; } action def A { assign D::x := 1; }", 0),
    ("part def D { attribute x; action def A { assign x := 1; } }", 0),
    ("part def D { item x; } action def A { action b { in y; } flow D::x to b.y; }", 1),
    ("part def D { action x; } calc def C { D::x }", 1),
    ("part def D { action x; } occurrence def O { individual occurrence i :> D::x; snapshot n :> D::x; }", 2),
    ("part def D { action x; } part def H { perform D::x { } event D::x { } }", 2),
    ("part def D { action x; } part def H { ref perform D::x; private event D::x; }", 2),
    ("package Q { constraint c; action x; requirement r; } constraint def H { assert Q::c; assert not "
     "Q::c; }", 0),
    ("package Q { action x; } state def H { entry Q::x; do Q::x; exit Q::x; }", 0),
    ("package Q { action x; } state def H { entry Q::x { } do Q::x { } exit Q::x { } }", 0),
    ("package Q { action x { action y; } } state def H { entry Q::x.y; }", 0),
    ("package Q { action x; } state def H { state a; state b; transition first a do Q::x then b; }", 0),
    ("package Q { part v; } variation part def V { variant Q::v; }", 0),
    ("package Q { part v; } variation part def V { variant Q::v { } variant part w; }", 0),
    ("package Q { action x; } action def A { action b; first Q::x; then b; }", 0),
    ("package Q { action x; } action def A { action b; first b if true then Q::x; }", 0),
    ("package Q { action x; } action def A { action b; if true then Q::x; }", 0),
    ("package Q { state x; } state def A { state b; transition t first Q::x then b; transition first b "
     "then Q::x; }", 0),
    ("package Q { state x; } state def A { entry; then Q::x; state b; accept Q then Q::x; }", 0),
    ("package Q { part x { part y; } } part a; connection connect a to Q::x.y; connection c connect Q::x "
     "to a; connection : C connect Q::x to a; connection def C;", 0),
    ("package Q { part x; } part a; connection c connect (a, Q::x); connection c2 connect e ::> Q::x to f "
     "references a;", 0),
    ("package Q { action x; } action def A { action b; succession s first Q::x then b; succession first b "
     "then Q::x; }", 0),
    ("package Q { action x; } action def A { succession flow Q::x.a to Q::x.b; }", 0),
    ("package Q { attribute x; } part def A { attribute y; binding b bind y = Q::x; binding bind y = "
     "Q::x; }", 0),
    ("part def D { part g; part h; } part def I { private import D::*; connect g to h; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; allocate g to h; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; bind g = h; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; flow g.a to h.a; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; first g then h; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; message from g to h; }", 2),
    ("part def D { part g; part h; } part def I { private import D::*; interface g to h; }", 2),
    ("part def D { part g; part h; } private import D::*; connect g to h;", 0),
    ("part def D { part g; part h; } private import D::*; allocate g to h;", 0),
    ("part def D { part g; part h; } private import D::*; part a; allocate g to a;", 1),
    ("part def D { part g; part h; } connect D::g to D::h;", 0),
    ("part def D { part g; part h; } bind D::g = D::h;", 2),
    ("part def D { part g; part h; } allocate D::g to D::h;", 0),
    ("part def D { part g; part h; } first D::g then D::h;", 2),
    ("part def D { part g; part h; } message from D::g to D::h;", 2),
    ("part def D { requirement r; part p; } part def I { private import D::*; satisfy r by p; }", 2),
    ("part def D { requirement r; } part def I { private import D::*; part p; satisfy r by p; }", 1),
    ("part def D { part g; } part def E { part h; } private import D::*; private import E::*; allocate g "
     "to h;", 2),
    ("part d { part g; part h; } private import d::*; allocate g to h;", 0),
    ("part d { part g; part h; } allocate d::g to d::h;", 0),
    ("part d { part g; } part a; allocate d::g to a;", 1),
    ("part d { part g; } private import d::*; part a; allocate g to a;", 1),
    ("part def D { part g { part m; } } private import D::*; part a; allocate g.m to a;", 1),
    ("part def D { action x; } action def A { private import D::*; action b; first x then b; }", 1),
    ("part def D { action x; } action def A { private import D::*; action b; first b; then x; }", 1),
    ("part def D { state x; } state def A { private import D::*; state b; transition first b then x; }", 1),
    ("part def D { state x; } state def A { private import D::*; state b; transition first x then b; }", 0),
    ("part def D { state x; } state def A { private import D::*; state b; accept Q then x; } attribute "
     "def Q;", 1),
    ("part def D { state x; } state def A { state b; transition first b then D::x; transition first b "
     "then D::x; }", 2),
    ("state def D { state x; state def A { state b; transition first x then b; } }", 0),
    ("state def D { state x; state def A { state b; transition first b then x; } }", 1),
    ("state def D { state x; state s { state b; transition first b then x; } }", 1),
    ("state def D { state x; state s { state b; transition first x then b; } }", 1),
    ("part def D { attribute x; } part def A { private import D::*; attribute y = x + 1; constraint { x > "
     "1 } }", 2),
    ("part def D { attribute x; } part def A { private import D::*; assert constraint { x > 1 } }", 1),
    ("part def D { attribute x; } calc def A { private import D::*; return : Real = x; }", 1),
    ("part def D { attribute x; } action def A { private import D::*; assign x := 1; }", 0),
    ("part def D { attribute x; } action def A { private import D::*; send x to self; }", 1),
    ("part def D { port x; } action def A { private import D::*; accept s via x; }", 1),
    ("part def D { attribute x; alias y for x; part def A { attribute z = y; } }", 1),
    ("part def D { attribute x; } alias y for D::x; part a { attribute z = y; }", 1),
    ("part def D { attribute x; attribute z = D::x; } part d : D { attribute w = D::x; attribute v = x; }", 0),
    ("part def D { attribute x; } part d : D; attribute w = d.x; attribute w2 = d::x;", 1),
    ("part def D { attribute x; } part d :> e; part e : D { attribute w; } part f :> d { attribute z = w; "
     "attribute z2 = x; attribute z3 = D::x; attribute z4 = e::w; }", 0),
    ("part def D { attribute x; } part d { part e : D; part f { attribute z = e.x; part def G { attribute "
     "q = e.x; } } }", 1),
    ("part def D { action a; } part def E { perform D::a; perform a2; } action a2;", 1),
    ("part def D { part g; } part def I :> D { part def J :> D { part c :> g; } }", 0),
    ("part def D { part g; } part def I { part c : D { part k :> g; part l :>> g; } }", 0),
    ("part def D { part g; } part def I { part c : D { part def M { part k :> g; } } }", 1),
    ("package Q { part def D { part g; } } package R { private import Q::*; part def F :> D { part h :> "
     "g; } part z :> D::g; }", 1),
    ("package Q { part def D { part g; } part def E :> D { part g2 :>> g; part g3 :>> D::g; } }", 0),
    ("use case def U { subject s; actor a; } use case u : U { subject :>> s; actor :>> a; }", 0),
    ("use case def U { subject s; actor a; } use case def V { include use case u : U { actor :>> a; "
     "subject :>> s; } }", 0),
    ("requirement def R { subject s; attribute m; } requirement r : R { subject :>> s; attribute :>> m = "
     "1; :>> R::m; }", 0),
    ("item def T { attribute t; } metadata def M { attribute m; ref :>> annotatedElement : "
     "SysML::PartUsage; } part p { @M { m = 1; } }", 0),
    ("part def D { attribute x; } part d : D { :>> x = 1; } part e { part f : D { :>> x = 2; :>> D::x = "
     "3; } }", 0),
    ("part def D { attribute x; part def I { part j : K { :>> x = 1; } } } part def K { attribute x; }", 0),
    ("connection def C { end part a; end part b; } connection c : C { end part a1 :>> a; end part b1 ::> "
     "p; } part p;", 0),
    ("action def A { in x; out y; action b { in x2 = x; } bind y = x; } action a : A { in x = 1; }", 0),
    ("state def S { state a; entry action e; do action d; transition t first a then a; state b { perform "
     "d; } }", 0),
    ("part def D { attribute x; } part d :> e; part e : D { attribute w; } part f :> d { attribute z3 = "
     "D::x; }", 0),
    ("part def D { attribute x; } part d :> e; part e : D { attribute w; } part f :> d { attribute z4 = "
     "e::w; }", 0),
    ("part def D { attribute x; } part e : D { attribute w; } part f :> e { attribute z4 = e::w; "
     "attribute z3 = D::x; }", 0),
    ("part def D { part g; part h; } part def I { allocate D::g to D::h; }", 2),
    ("part def D { part g; part h; } part def I { connect D::g to D::h; }", 2),
    ("part def D { part g; part h; } part i { connect D::g to D::h; }", 2),
    ("part def D { part g; part h; } part i { allocate D::g to D::h; }", 2),
    ("part def D { part g; part h; } part i { private import D::*; allocate g to h; }", 2),
    ("part def D { port g; port h; } interface D::g to D::h;", 0),
    ("part def D { port g; port h; } part def I { interface D::g to D::h; }", 2),
    ("part def D { part g; part h; } succession first D::g then D::h;", 2),
    ("part def D { item g; item h; } flow from D::g to D::h;", 2),
    ("part def D { item g { item a; } item h { item a; } } flow from D::g.a to D::h.a;", 2),
    ("part def D { item g { item a; } item h { item a; } } succession flow D::g.a to D::h.a;", 2),
    ("part def D { part g; part h; } connection connect (D::g, D::h);", 0),
    ("part def D { part g; part h; part i; } connection connect (D::g, D::h, D::i);", 0),
    ("part def D { part g; part h; } connection { end a ::> D::g; end b ::> D::h; }", 0),
    ("part def D { part g; part h; } connection : C connect (D::g, D::h); connection def C { end part a; "
     "end part b; }", 0),
    ("part def D { part g; part h; } part x; connection connect (D::g, D::h, x);", 2),
    ("part def D { part g; } part def E :> D { part h; } connect D::g to E::h;", 0),
    ("part def D { part g; part i; } part def E :> D { part h; } connect E::g to E::i;", 0),
    ("part def D { part g { part m; } part h; } connect D::g.m to D::h;", 0),
    ("part d { part g { part m; } part h; } connect d.g to d.h; connect d::g::m to d::h;", 1),
    ("part d { part g { part m; } part h; } connect d::g to d::g::m;", 1),
    ("part def D { part g; part h; } package Z { allocate D::g to D::h; }", 0),
    ("part def D { part g; part h; } dependency D::g to D::h;", 0),
    ("part def D { requirement r; part p; } satisfy D::r by D::p;", 2),
    ("part def D { requirement r; } part p; satisfy D::r by p;", 1),
    ("part def D { part p; } requirement r; satisfy r by D::p;", 1),
    ("part def D { part g; part h; } part def I { part g; part k { connect g to g; allocate g to g; bind "
     "g = g; } }", 6),
    ("part def D { action x; } action def A { action b; first D::x; then b; }", 0),
    ("part def D { action x; action def A { action b; first x; then b; } }", 0),
    ("part def D { action x; action def A { action b; first x if true then b; } }", 0),
    ("part def D { action x; action a { action b; first x; then b; } }", 1),
    ("part def D { action x; action a { action b; first x then b; } }", 1),
    ("part def D { state x; } state def A { state b; transition D::x then b; }", 0),
    ("part def D { part g; part i { connection { end a ::> g; end b ::> g; } } }", 2),
    ("part def D { part g; part def I { connection { end a ::> g; end b ::> g; } } }", 2),
    ("part def D { part g; part h; } part def I { connection { end a ::> D::g; end b ::> D::h; } }", 2),
    ("part def D { part g; } part x; connection { end a ::> D::g; end b ::> x; }", 1),
    ("part def D { part g; } part x; connection { end a = D::g; end b ::> x; }", 1),
    ("part def D { part g; } part x; connection connect a ::> D::g to b ::> x;", 1),
    ("part def D { part g; } part f : D; part k = f { connect g to g; ref r = g; part q :> g; }", 0),
    ("part def D { part g; } part f : D; part k :> f { connect g to g; ref r = g; part q :> g; }", 0),
    ("part def D { part g; } part f : D; part k ::> f { ref r = g; part q :> g; connect g to q; }", 0),
    ("part def D { part g; part i { message from g to g; } }", 0),
    ("part def D { part g; part i { flow g.a to g.a; } }", 2),
    ("part def D { part g; part i { bind g = g; } }", 2),
    ("part def D { action g; action i { action k; decide; if true then g; else g; } }", 2),
    ("part def D { action g; action i { action k; if true { perform g; } } }", 0),
    ("part def D { part p; requirement r; part i { satisfy r by p; } }", 0),
    ("part def D { part p; requirement r; part i { part p2; satisfy r by p2; } }", 0),
    ("package P2 { part v { part p; part q { connect P2::v::p to P2::v::q; } } }", 2),
    ("package P2 { part v { part p; part q { ref r = P2::v::p; part s :> P2::v::p; } connect P2::v::p to "
     "P2::v::q; } }", 0),
    ("part def V { part p; connect V::p to V::p; bind V::p = V::p; } part v : V { connect V::p to V::p; }", 0),
    ("constraint def C; part def D { constraint c; } assert D.c; part f { constraint c; constraint def E "
     "{ assert f.c; } } assert f.c;", 0),
    ("action def X { action a; for i in 1..2 { action c; then a; } }", 1),
    ("action def X { action a; action b; for i in 1..2 { action c; first c then b; } }", 1),
    ("action def X { action a; for i in 1..2 { action c; } then a; }", 0),
    ("action def X { action a; loop { action c; then a; } until true; }", 1),
    ("action def X { action a; if true { action c; then a; } }", 1),
    ("action def X { action a; if true { action c; first c then a; } }", 1),
    ("action def X { action a; if true { action c; first a then c; } }", 1),
    ("action def X { action a; if true { action c; perform a; ref r = a; bind r = a; } }", 0),
    ("action a; action def A { action b; first b then a; first a; then b; then a; }", 0),
    ("action a; action def A { if true { action b; first b then a; } }", 0),
    ("part def D { part g; port q; } part x : D; part f { connect x.g to x.q; allocate x::g to x.q; }", 1),
    ("part def D { part g; } part def E { part d : D; part h :> d.g; ref k = d.g; part l :> d::g; perform "
     "d::g; }", 2),
    ("part def D { state x; state s { state b; transition first x then b; } state def T { state b; "
     "transition first x then b; } }", 1),
    ("action def A { out o; } part def D { perform action a : A; ref p = a.o; action b { in i = a.o; } "
     "part def X { ref p2 = a.o; } }", 1),
    ("part def D { ref part g; } part def I { ref part d : D; part x :> d; part y :> x { connect g to x; "
     "} }", 1),
    ("part def D { part g; } part def I { part d : D[2]; part y = d#(1) { ref z = g; } }", 0),
    ("part def D { part g; } part def I { part d : D; part y = d as D { ref z = g; } }", 0),
    ("requirement def R { subject s : D; require constraint { s.g > 1 } } part def D { attribute g; } "
     "requirement r : R { require constraint { s.g > 1 } }", 0),
    ("verification def V { subject s : D; objective o { verify r; } action t { in x = s.g; } } part def D "
     "{ attribute g; } requirement r;", 0),
    ("requirement def R { requirement q; } verification def V { objective { verify R::q; } } verification "
     "v { objective { verify R::q; } }", 2),
    ("part def D { part g; } view v { expose D; render rr; } rendering rr; view def V2 { rendering r2; "
     "render r2; } view v2 : V2 { render r2; }", 0),
    ("part def P1 { attribute m; calc c { in x = m; m * 2 } constraint k { m > 1 } } part p : P1 { "
     "constraint k2 { m > 1 } part q { constraint k3 { m > 1 } } }", 0),
    ("item def I1 { attribute a1; } action def S { accept x : I1; ref y = x.a1; action z { ref y2 = x.a1; "
     "} } state def T { state a; state b; transition first a accept x : I1 do action q { ref y3 = x.a1; } "
     "then b; }", 0),
    ("occurrence def O { part a; part b; message m from a to b; occurrence o2 { message n from a to b; "
     "event m; } occurrence def O3 { event a; } }", 1),
    ("use case def U { subject s; actor a; include use case v { actor :>> a2 = a; } } use case def V0 { "
     "actor a2; }", 0),
    ("part def Base { port p; } part def Sub :> Base { part inner { port q; connect p to q; } connect p "
     "to inner.q; bind p = inner.q; }", 1),
    ("analysis def An { subject s : D; objective o; return r = s.x; calc k { s.x } } part def D { "
     "attribute x; } analysis an : An { subject s2 :>> s = d; } part d : D;", 0),
    ("part def F { part a; } part f : F; part def A { part g = f::a; ref h = f.a; part k :> f::a; }", 2),
    ("part def D { port p; port t; action def A { action s1 send via p to t; } }", 2),
    ("part def D { port p; port t; action def A { action s1 send 1 via p to t; } }", 2),
    ("part def D { part g; part h; } connection c { end a ::> D::g; end b ::> D::h; }", 0),
    ("part def D { part g; part h; } connection def C { end a ::> D::g; end b ::> D::h; }", 2),
    ("part def D { part g; part h; } connection def C { end a; end b; } connection : C { end :>> a ::> "
     "D::g; end :>> b ::> D::h; }", 0),
    ("part def D { part g; part h; } connection def C { end a; end b; } part def I { connection : C "
     "connect a ::> D::g to b ::> D::h; }", 2),
    ("part def D { part g; part h; } connection def C { end a; end b; } connection c : C connect a ::> "
     "D::g to b ::> D::h;", 0),
    ("package Q { part x; part y; } connection c connect a ::> Q::x to b ::> Q::y; connection d connect a "
     "::> Q::x to Q::y;", 0),
    ("state def D { state x { state a; state b; transition first x then b; } }", 1),
    ("state x { state a; state b; transition first x then b; }", 0),
    ("state def D { state x { state a; state b; transition first x accept after 3 then b; transition "
     "first D::x then a; } state y { state c; transition first x then c; } }", 3),
    ("state def D { state x { state w { state a; transition first x then a; } } }", 1),
    ("action def D { action x { action b; first x then b; } action y { action b; first y; then b; } }", 2),
    ("part def T; part d { part g { part h; } } part c : Nope { part i = d::g; part j :> d::g::h; }", 2),
    ("part def T { part g; } part def I :> Nope { part j :> T::g; } part def J { part k : Nope { part l "
     ":> T::g; } }", 2),
    ("part d { part g; } part def I :> Nope { part j = d::g; }", 1),
    ("state def D { state x { state a; transition first x then x; transition first a then x; } }", 3),
    ("part def D { part a { part b; } variation part v { variant a.b; variant D::a; } }", 0),
    ("part d { part a; } part def E { variation part v { variant d.a; variant d::a; } }", 1),
    ("part def D { attribute m; } part d : D { :>> D::m = 3; }", 0),
    ("part def B { attribute m; } part def D :> B { :>> B::m = 3; } part x { :>> B::m = 4; }", 1),
])
def test_accessible_features_like_the_reference_implementation(members, count):
    ast, _issues, found = lint_text_with_locations(
        "package P {\n  private import ScalarValues::*;\n" + members + "\n}\n")
    assert ast.get("type") != "error", ast.get("message")
    errors = [i["message"] for i in found if i["severity"] == "error" and i["message"].startswith(MESSAGE)]
    assert len(errors) == count


@pytest.mark.parametrize("reference, edit", [
    ("f::a", {"find": "f::a", "replace": "f.a"}),
    ("F::a", None),  # 定義の feature は、`.` に変えても届かない
    ("Q::f::a", {"find": "Q::f::a", "replace": "Q::f.a"}),
    ("f::a::b", None),  # 直すところが 1 つに決まらない
])
def test_the_rewrite_with_a_dot_is_suggested_only_when_it_works(reference, edit):
    _ast, _issues, found = lint_text_with_locations(
        "package Q { part def F { part a { part b; } } part f : F; part def A { part g = " + reference + "; } }")
    errors = [i for i in found if i["severity"] == "error"]
    assert [i["message"].startswith(MESSAGE) for i in errors] == [True]
    assert (errors[0]["suggestion"] or {}).get("edit") == edit
