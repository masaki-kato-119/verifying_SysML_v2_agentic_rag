package Act {
    private import ScalarValues::*;
    item def Msg;
    port def P;
    part def Sys { port p : P; }
    part sys : Sys;
    action def Flowy { in x : Real; out y : Real; inout z : Real;
        first start;
        then fork f1;
            then a1;
            then a2;
        action a1 { out o1 : Real; }
        action a2 { in i1 : Real; }
        first a1 then j1;
        first a2 then j1;
        join j1;
        then decide d1;
            if x > 1.0 then b1;
            else b2;
        action b1; action b2;
        first b1 then m1; first b2 then m1;
        merge m1;
        then action s1 send new Msg() via sys.p;
        then action r1 accept m : Msg via sys.p;
        then assign x := 2.0;
        then done;
        flow a1.o1 to a2.i1;
        flow of Real from a1.o1 to a2.i1;
        bind y = x;
        action nested { first start; then action n1; then done; }
        if x > 2.0 { action th; } else { action el; }
        while x > 3.0 { action bd; }
        for i : Integer in 1..3 { action lp; }
        perform action pa : Other;
        succession named first b1 then b2;
        message of Msg from a1 to a2;
        terminate;
    }
    action def Other;
    action inst : Flowy;
}
