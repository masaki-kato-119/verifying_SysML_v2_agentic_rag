package CoffeeStates {
    import ScalarValues::*;
    private import CoffeeStructure::*;

    state def CoffeeMachineState {
        state waiting;
        state preheating;
        state brewing;
        state cleaning;
        state error;

        transition beginPreheat first waiting then preheating;
        transition beginExtraction first preheating then brewing;
        transition extractionComplete first brewing then waiting;
        transition beginCleaning first waiting then cleaning;
        transition cleaningComplete first cleaning then waiting;
        transition waterDepleted first preheating then error
            if CoffeeStructure::CoffeeMachine::waterTank.remaining_L <= 0;
    }
}
