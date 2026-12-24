package Meta {
    private import ScalarValues::*;
    metadata def Tag { attribute w : Integer; attribute s : String; }
    metadata def Safe;
    part def Wheel { @Tag { w = 3; s = "a"; } }
    part one : Wheel { @Safe; @Tag { w = 4; } attribute z : Real; }
    attribute def A { attribute q : Real { @Tag { w = 5; } } }
}
