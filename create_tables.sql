-- Create tables based on knowledge graph
-- To create the database using SQLite: sqlite3 energy.db < create_tables.sql
-- Use SQLite viewer extension in VS code to visualize database


-- Researcher: stores the researchers who perform simulation runs
-- The relationship SimulationRun → performedBy → Researcher 
-- is represented by storing researcher_id as a foreign key in the SimulationRun table.
CREATE TABLE Researcher (
    researcher_id       VARCHAR(20)     PRIMARY KEY,
    researcher_name     VARCHAR(100)    NOT NULL
);

-- SimulationSoftware: stores  information  about  the  software  used  to  perform simulations
-- The relationship SimulationRun → usesSoftware → SimulationSoftware 
-- is represented using the foreign key software_id in SimulationRun. 
CREATE TABLE SimulationSoftware (
    software_id         VARCHAR(20)     PRIMARY KEY,
    software_name       VARCHAR(100)    NOT NULL,
    software_version    VARCHAR(20)
);

-- SimulationInput: superclass of WeatherData, BuildingModel and ParameterSet.
-- Each input is stored once here (with its type) and once in its subclass table,
-- using the same ID, in the same way as SimulationRun and ReproductionRun.
CREATE TABLE SimulationInput(
    input_id            VARCHAR(20)     PRIMARY KEY,
    input_type          VARCHAR(30)     NOT NULL,
        CHECK (input_type IN ('WeatherData', 'BuildingModel', 'ParameterSet'))
);

-- WeatherData: stores weather datasets used as simulation input
-- The relationship SimulationRun → usesWeatherData → WeatherData 
-- is represented using weather_id as a foreign key in SimulationRun.
CREATE TABLE WeatherData (
    weather_id          VARCHAR(20)     PRIMARY KEY,
    weather_location    VARCHAR(100)    NOT NULL,
    FOREIGN KEY (weather_id) REFERENCES SimulationInput(input_id)
);

-- BuildingModel: stores the building model used as input to a simulation
-- The relationship SimulationRun → usesBuildingModel → BuildingModel 
-- is represented using model_id as a foreign key in SimulationRun.
CREATE TABLE BuildingModel (
    model_id            VARCHAR(20)     PRIMARY KEY,
    model_version       VARCHAR(20),
    FOREIGN KEY (model_id) REFERENCES SimulationInput(input_id)
);

-- ParameterSet: stores collections of simulation parameters
-- A parameter set can contain several simulation parameters. Instead of storing all parameters 
-- inside one field, each parameter is represented separately in the SimulationParameter table. 
CREATE TABLE ParameterSet(
    parameter_set_id    VARCHAR(20)     PRIMARY KEY,
    parameter_set_name  VARCHAR(100)    NOT NULL,
    FOREIGN KEY (parameter_set_id) REFERENCES SimulationInput(input_id)
);

-- SimulationParameter: stores individual parameter values
-- parameter_set_id is a foreign key referring to ParameterSet. 
-- This represents the relationship: ParameterSet 1 → N SimulationParameter 
CREATE TABLE SimulationParameter(
    parameter_id        VARCHAR(20)     PRIMARY KEY,
    parameter_set_id    VARCHAR(20)     NOT NULL,
    parameter_name      VARCHAR(100)    NOT NULL,
    parameter_value     DECIMAL(12, 4),
    parameter_unit      VARCHAR(20),
    FOREIGN KEY (parameter_set_id)  REFERENCES ParameterSet(parameter_set_id)
);

-- SimulationRun: SimulationRun is the central table in the relational structure. 
-- A simulation run is related to a researcher, building model, weather dataset, parameter set, and 
-- simulation software. The table therefore contains foreign keys to all of these tables.
CREATE TABLE SimulationRun(
    run_id              VARCHAR(20)     PRIMARY KEY,
    execution_time      TIMESTAMP,
    researcher_id       VARCHAR(20)     NOT NULL,
    software_id         VARCHAR(20)     NOT NULL,
    weather_id          VARCHAR(20)     NOT NULL,
    model_id            VARCHAR(20)     NOT NULL,
    parameter_set_id    VARCHAR(20)     NOT NULL,
    FOREIGN KEY (researcher_id)     REFERENCES Researcher(researcher_id),
    FOREIGN KEY (software_id)       REFERENCES SimulationSoftware(software_id),
    FOREIGN KEY (weather_id)        REFERENCES WeatherData(weather_id),
    FOREIGN KEY (model_id)          REFERENCES BuildingModel(model_id),
    FOREIGN KEY (parameter_set_id)  REFERENCES ParameterSet(parameter_set_id)
);

-- ReproductionRun 
-- ReproductionRun is a subclass of SimulationRun.
-- run_id  is  both  the  primary  key  of  ReproductionRun  and  a  foreign  key  referring  to SimulationRun.
-- reproduces_run_id is another foreign key to SimulationRun, 
-- representing the relationship: ReproductionRun → reproduces → SimulationRun
CREATE TABLE ReproductionRun (
    run_id              VARCHAR(20)     PRIMARY KEY,
    reproduces_run_id   VARCHAR(20)     NOT NULL,
    FOREIGN KEY (run_id)            REFERENCES SimulationRun(run_id),
    FOREIGN KEY (reproduces_run_id) REFERENCES SimulationRun(run_id),
    CHECK (run_id <> reproduces_run_id) -- a run cannot reproduce itself
);

-- EnergyResult: stores results produced by simulation runs.
-- run_id is a foreign key referring to SimulationRun. 
-- This foreign key represents both directions of the RDF relationship: 
-- SimulationRun → producesResult → EnergyResult and EnergyResult → resultOf → SimulationRun 
CREATE TABLE EnergyResult (
    result_id           VARCHAR(20)     PRIMARY KEY,
    run_id              VARCHAR(20)     NOT NULL UNIQUE,
    energy_value        DECIMAL(14, 2),
    energy_unit         VARCHAR(10),
    FOREIGN KEY (run_id)            REFERENCES SimulationRun(run_id)
);