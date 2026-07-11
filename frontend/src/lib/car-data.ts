export const CAR_MODELS: Record<string, string[]> = {
  Fiat: ["Egea", "Egea Cross", "500", "Panda", "Punto", "Doblo", "Tipo", "Linea"],
  Ford: ["Focus", "Fiesta", "Kuga", "Puma", "Courier", "Mondeo", "EcoSport", "Ranger"],
  Renault: ["Clio", "Megane", "Captur", "Symbol", "Talisman", "Kadjar", "Taliant", "Duster"],
  Volkswagen: ["Golf", "Polo", "Passat", "Tiguan", "T-Roc", "Jetta", "Caddy", "Arteon"],
  Toyota: ["Corolla", "Yaris", "C-HR", "RAV4", "Hilux", "Auris", "Camry", "Corolla Cross"],
  Hyundai: ["i20", "i10", "Tucson", "Bayon", "Elantra", "Kona", "Accent Blue", "Santa Fe"],
  Peugeot: ["208", "308", "3008", "2008", "508", "5008", "Partner", "301"],
  Opel: ["Corsa", "Astra", "Insignia", "Mokka", "Crossland", "Grandland", "Combo"],
  Citroen: ["C3", "C4", "C-Elysee", "Berlingo", "C5 Aircross", "C4 Cactus"],
  Dacia: ["Duster", "Sandero", "Sandero Stepway", "Jogger", "Spring", "Logan"],
  Honda: ["Civic", "CR-V", "Jazz", "HR-V", "Accord"],
  Nissan: ["Qashqai", "Micra", "Juke", "X-Trail", "Navara"],
  Kia: ["Sportage", "Ceed", "Rio", "Stonic", "Sorento", "Picanto"],
  Skoda: ["Octavia", "Fabia", "Superb", "Kamiq", "Karoq", "Scala"],
  Seat: ["Leon", "Ibiza", "Arona", "Ateca"],
  BMW: ["3 Serisi", "5 Serisi", "1 Serisi", "X1", "X3", "X5", "2 Serisi"],
  "Mercedes-Benz": ["C Serisi", "E Serisi", "A Serisi", "GLA", "GLC", "CLA", "Vito"],
  Audi: ["A3", "A4", "A6", "Q3", "Q5", "Q2"],
  Volvo: ["XC40", "XC60", "S60", "V60", "XC90"],
  Mazda: ["3", "CX-5", "2", "6", "CX-3"],
  Mitsubishi: ["Space Star", "ASX", "Outlander", "L200"],
  Suzuki: ["Vitara", "Swift", "S-Cross", "Baleno"],
  Chevrolet: ["Aveo", "Cruze", "Spark", "Captiva"],
  "Alfa Romeo": ["Giulietta", "Giulia", "Stelvio"],
  Mini: ["Cooper", "Countryman", "Clubman"],
  Jeep: ["Renegade", "Compass", "Grand Cherokee"],
  "Land Rover": ["Discovery Sport", "Range Rover Evoque", "Defender"],
  Porsche: ["Macan", "Cayenne", "911", "Panamera"],
  Tesla: ["Model 3", "Model Y", "Model S", "Model X"],
  Tofaş: ["Şahin", "Doğan", "Kartal"],
};

export const CAR_BRANDS: string[] = Object.keys(CAR_MODELS).sort((a, b) =>
  a.localeCompare(b, "tr")
);

export const ALL_MODELS: string[] = Array.from(
  new Set(Object.values(CAR_MODELS).flat())
).sort((a, b) => a.localeCompare(b, "tr"));

export const ENGINE_CODES: Record<string, string[]> = {
  Fiat: ["1.3 Multijet", "1.6 Multijet", "1.4 Fire", "1.2 Fire", "0.9 TwinAir", "1.6 E-torQ"],
  Ford: ["1.5 TDCi", "1.6 TDCi", "2.0 TDCi", "1.0 EcoBoost", "1.5 EcoBoost", "1.6 Ti-VCT"],
  Renault: ["1.5 dCi", "1.6 dCi", "0.9 TCe", "1.2 TCe", "1.3 TCe", "1.6 16V"],
  Volkswagen: ["1.6 TDI", "1.9 TDI", "2.0 TDI", "1.4 TSI", "1.4 TFSI", "1.0 TSI", "2.0 TFSI"],
  Toyota: ["1.4 D-4D", "1.6 Valvematic", "1.8 Hybrid", "2.0 D-4D", "1.5 Hybrid"],
  Hyundai: ["1.4 CRDi", "1.6 CRDi", "1.4 MPI", "1.6 GDI", "1.0 T-GDI"],
  Peugeot: ["1.6 HDi", "1.6 BlueHDi", "1.2 PureTech", "1.6 THP", "2.0 HDi"],
  Opel: ["1.3 CDTI", "1.6 CDTI", "1.4 Turbo", "1.6 Turbo", "1.0 Turbo"],
  Citroen: ["1.6 HDi", "1.6 BlueHDi", "1.2 PureTech", "1.6 THP"],
  Dacia: ["1.5 dCi", "0.9 TCe", "1.0 SCe", "1.3 TCe"],
  Honda: ["1.6 i-DTEC", "1.5 VTEC Turbo", "1.4 i-VTEC", "1.8 i-VTEC"],
  Nissan: ["1.5 dCi", "1.6 dCi", "1.2 DIG-T", "1.6 DIG-T"],
  Kia: ["1.4 CRDi", "1.6 CRDi", "1.0 T-GDI", "1.6 GDI"],
  Skoda: ["1.6 TDI", "2.0 TDI", "1.0 TSI", "1.4 TSI", "1.5 TSI"],
  Seat: ["1.6 TDI", "2.0 TDI", "1.0 TSI", "1.4 TSI"],
  BMW: ["116d", "118d", "120d", "318d", "320d", "330d", "116i", "118i", "120i", "320i"],
  "Mercedes-Benz": ["180 CDI", "200 CDI", "220 CDI", "180", "200", "220"],
  Audi: ["1.6 TDI", "2.0 TDI", "1.4 TFSI", "2.0 TFSI", "1.8 TFSI"],
  Volvo: ["D2", "D3", "D4", "D5", "T3", "T4", "T5"],
  Mazda: ["1.5 SkyActiv-D", "2.2 SkyActiv-D", "1.5 SkyActiv-G", "2.0 SkyActiv-G"],
  Mitsubishi: ["1.6 DI-D", "2.2 DI-D", "1.6 MIVEC"],
  Suzuki: ["1.3 DDiS", "1.4 Boosterjet", "1.0 Boosterjet"],
  Chevrolet: ["1.3 CDTI", "1.6 CDTI", "1.4 Turbo"],
  "Alfa Romeo": ["1.6 JTDm", "2.0 JTDm", "1.4 TB", "1.75 TBi"],
  Mini: ["1.5 D", "2.0 D", "1.5", "2.0"],
  Jeep: ["1.6 MultiJet", "2.0 MultiJet", "1.3 Turbo"],
  "Land Rover": ["2.0 D", "2.2 D", "3.0 D", "2.0 Si4"],
  Porsche: ["2.0", "3.0", "3.6"],
  Tesla: ["Standard Range", "Long Range", "Performance"],
  Tofaş: ["1.3 Multijet", "1.6 Multijet", "1.4 Fire"],
};

export const ALL_ENGINE_CODES: string[] = Array.from(
  new Set(Object.values(ENGINE_CODES).flat())
).sort((a, b) => a.localeCompare(b, "tr"));
