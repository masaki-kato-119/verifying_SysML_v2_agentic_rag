package Rel {
    private import ScalarValues::*;
    part def Wheel { attribute size : Real; }
    part def BigWheel :> Wheel;
    part def Car { part wheels[4] : Wheel; part spare : Wheel; ref part driver : Person; attribute w : Real; attribute list : Real[0..*]; }
    part def Person;
    part def Truck :> Car { part :>> wheels[6] : BigWheel; part mainWheel :> wheels; part other :>> spare; attribute :>> w = 3.0; attribute w2 :> w; }
    individual part def Car1 :> Car;
    part car : Car { action go; state mode; exhibit state m2; item cargo; occurrence occ; enum e : Color; calc c1; constraint k1 { w > 0 } assert constraint { w > 1 } }
    enum def Color { red; green; }
    connection def Link { end part a : Car; end part b : Person; }
    connection link : Link connect car to person;
    part person : Person;
    allocation def Alloc;
    allocate car to person;
    dependency from Car to Person;
    metadata def Tag;
    part tagged { @Tag; }
    abstract part unnamedless;
    variation part def Choice { variant part one : Wheel; variant part two : Wheel; }
    alias Auto for Car;
    comment about Car /* a comment on car */
    view def V; viewpoint def VP; concern def C1; rendering def R1;
    allocation al : Alloc allocate car to person;
    part p2 : Car, Person;
    derived attribute de : Real = 1.0;
    analysis def An { subject s : Car; return r : Real; objective o { doc /* minimize */ } }
    analysis an1 : An { subject s : Car; }
    calc calc1 { in x : Real; return y : Real = x; }
    requirement def <'R1'> Req1 { subject c : Car; doc /* text */ attribute lim : Real; assume constraint { lim > 0 } requirement sub1 : Req2 { subject c : Car; } }
    requirement def Req2 { subject c : Car; stakeholder st : Person; actor ac : Person; }
    requirement r1 : Req1;
    part sat { satisfy requirement r2 : Req1; satisfy r1; }
    verification ver1 { subject x : Car; objective { verify r1; } }
    use case uc1 { subject sy : Car; actor a1 : Person; include use case uc2; }
    use case uc2 { subject sy : Car; }
}
