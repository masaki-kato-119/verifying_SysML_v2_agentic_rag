package Sample {
    private import ScalarValues::*;
    private import ISQ::*;
    enum def Mode { enum on; enum off; }
    item def Fuel;
    attribute def Load { attribute kg : Real; }
    port def FuelPort { out item fuel : Fuel; }
    interface def FuelInterface { end supplier : FuelPort; end consumer : ~FuelPort; }
    abstract part def Machine { attribute mass : Real; doc /* a machine */ }
    part def Engine :> Machine { attribute power : Real default = 100.0; port fuelIn : ~FuelPort; }
    part def BigEngine :> Engine { attribute :>> power = 200.0; }
    part def Tank { port fuelOut : FuelPort; ref part owner : Machine; }
    part vehicle : Machine {
        part engine[1] : BigEngine;
        part tank[1..2] : Tank;
        interface fuelLine : FuelInterface connect supplier ::> tank.fuelOut to consumer ::> engine.fuelIn;
        attribute total : Real = engine.power;
        perform drive;
        connect engine to tank;
        bind total = engine.mass;
    }
    part racer :> vehicle;
    requirement def MassLimit { doc /* light enough */ subject v : Machine; attribute max : Real; require constraint { v.mass <= max } }
    requirement massReq : MassLimit;
    satisfy massReq by vehicle;
    calc def Sum { in a : Real; in b : Real; return : Real = a + b; }
    constraint def Positive { in x : Real; x > 0 }
    action def Start; action def Run;
    action drive {
        first start;
        then action ignite : Start { out item spark : Fuel; }
        then action run : Run { in item spark : Fuel; }
        then done;
        flow ignite.spark to run.spark;
    }
    state def Power {
        entry; then off;
        state off;
        state on { do drive; }
        transition switchOn first off accept Mode if true do drive then on;
        transition on_off first on then off;
    }
    verification def Weigh { subject v : Machine; objective { verify massReq; } }
    use case def Travel { subject v : Machine; actor driver : Machine; }
}
