package Sta {
    private import ScalarValues::*;
    attribute def Sig; attribute def Sig2 { attribute v : Real; }
    action def Do; action warm : Do; action cool : Do;
    port def P; part def M { port p : P; attribute t : Real; }
    state def S {
        do action run; exit action fin;
        entry action init; then idle;
        state idle { entry warm; do cool; exit warm; }
        state work { entry; then w1; state w1; state w2; transition first w1 accept Sig then w2; transition first w2 then done; }
        state par parallel { state q1; state q2; }
        transition t1 first idle accept Sig then work;
        transition t2 first work accept s : Sig2 if s.v > 1.0 do action eff { } then idle;
        transition t3 first work accept after 5 [SI::s] then par;
        transition t4 first par accept when m0.t > 0.0 then idle;
        transition t5 first idle if true then par;
        transition t6 first idle do warm then par;
        state typed : Sub;
        state last; then done;
    }
    state def Sub;
    part m0 : M;
    state top : S;
    part m : M { exhibit state es : S; exhibit top; }
}
