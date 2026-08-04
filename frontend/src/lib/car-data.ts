// BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.
// Kaynak: seed/car_tree.json
// Yeniden üretmek için: python -m seed.build_car_tree --emit
//
// Mobil taraftaki karşılığı (mobile/lib/core/data/car_data.dart) aynı
// kaynaktan üretilir; iki liste tanım gereği birebir aynıdır.

export const CAR_MODELS: Record<string, string[]> = {
  "Alfa Romeo": ["Giulietta", "Giulia", "Stelvio"],
  Audi: ["A3", "A4", "A6", "Q3", "Q5", "Q2"],
  BMW: ["3 Serisi", "5 Serisi", "1 Serisi", "X1", "X3", "X5", "2 Serisi"],
  Chevrolet: ["Aveo", "Cruze", "Spark", "Captiva"],
  Citroen: ["Berlingo", "C-Elysee", "C3", "C3 Aircross", "C4", "C4 Cactus", "C5 Aircross"],
  Dacia: ["Duster", "Sandero", "Sandero Stepway", "Jogger", "Spring", "Logan"],
  Fiat: ["Egea", "Egea Cross", "500", "Panda", "Punto", "Doblo", "Tipo", "Linea"],
  Ford: ["Focus", "Fiesta", "Kuga", "Puma", "Courier", "Mondeo", "EcoSport", "Ranger"],
  Honda: ["Civic", "CR-V", "Jazz", "HR-V", "Accord"],
  Hyundai: ["i20", "i10", "Tucson", "Bayon", "Elantra", "Kona", "Accent Blue", "Santa Fe"],
  Jeep: ["Renegade", "Compass", "Grand Cherokee"],
  Kia: ["Sportage", "Ceed", "Rio", "Stonic", "Sorento", "Picanto"],
  "Land Rover": ["Discovery Sport", "Range Rover Evoque", "Defender"],
  Mazda: ["3", "CX-5", "2", "6", "CX-3"],
  "Mercedes-Benz": ["C Serisi", "E Serisi", "A Serisi", "GLA", "GLC", "CLA", "Vito"],
  Mini: ["Cooper", "Countryman", "Clubman"],
  Mitsubishi: ["Space Star", "ASX", "Outlander", "L200"],
  Nissan: ["Juke", "Micra", "Navara", "Note", "Qashqai", "X-Trail"],
  Opel: ["Corsa", "Astra", "Insignia", "Mokka", "Crossland", "Grandland", "Combo"],
  Peugeot: ["208", "308", "3008", "2008", "508", "5008", "Partner", "301"],
  Porsche: ["Macan", "Cayenne", "911", "Panamera"],
  Renault: ["Clio", "Megane", "Captur", "Symbol", "Talisman", "Kadjar", "Taliant", "Duster"],
  Seat: ["Leon", "Ibiza", "Arona", "Ateca"],
  Skoda: ["Octavia", "Fabia", "Superb", "Kamiq", "Karoq", "Scala"],
  Suzuki: ["Vitara", "Swift", "S-Cross", "Baleno"],
  Tesla: ["Model 3", "Model Y", "Model S", "Model X"],
  "Tofaş": ["Şahin", "Doğan", "Kartal"],
  Toyota: ["Corolla", "Yaris", "C-HR", "RAV4", "Hilux", "Auris", "Camry", "Corolla Cross"],
  Volkswagen: ["Golf", "Polo", "Passat", "Tiguan", "T-Roc", "Jetta", "Caddy", "Arteon"],
  Volvo: ["XC40", "XC60", "S60", "V60", "XC90"],
};

export const ENGINE_CODES: Record<string, string[]> = {
  "Alfa Romeo": ["1.4 TB", "1.6 JTDm", "1.75 TBi", "2.0 JTDm", "2.2 JTDm"],
  Audi: ["1.0 TSI", "1.4 TFSI", "1.5 TSI", "1.6 TDI", "1.8 TFSI", "2.0 TDI", "2.0 TFSI"],
  BMW: ["116d", "116i", "118d", "118i", "120d", "120i", "20d", "30d", "318d", "320d", "320i", "330d", "N13", "N47"],
  Chevrolet: ["1.3 CDTI", "1.4", "1.4 Turbo", "1.6", "1.6 CDTI", "2.2 VCDi"],
  Citroen: ["1.2 PureTech", "1.5 BlueHDi", "1.6 BlueHDi", "1.6 HDi", "1.6 THP", "2.0 HDi"],
  Dacia: ["1.5 dCi", "0.9 TCe", "1.0 SCe", "1.3 TCe"],
  Fiat: ["1.3 Multijet", "1.6 Multijet", "1.4 Fire", "1.2 Fire", "0.9 TwinAir", "1.6 E-torQ"],
  Ford: ["1.0 EcoBoost", "1.5 EcoBoost", "1.5 TDCi", "1.6 TDCi", "1.6 Ti-VCT", "2.0 TDCi", "PowerShift (DCT)"],
  Honda: ["1.6 i-DTEC", "1.5 VTEC Turbo", "1.4 i-VTEC", "1.8 i-VTEC"],
  Hyundai: ["1.4 CRDi", "1.6 CRDi", "1.4 MPI", "1.6 GDI", "1.0 T-GDI"],
  Jeep: ["1.3 Turbo", "1.6 MultiJet", "2.0 MultiJet", "3.0 MultiJet"],
  Kia: ["1.0 T-GDI", "1.4 CRDi", "1.6 CRDi", "1.6 GDI", "2.2 CRDi"],
  "Land Rover": ["2.0 D", "2.2 D", "3.0 D", "2.0 Si4"],
  Mazda: ["1.5 SkyActiv-D", "2.2 SkyActiv-D", "1.5 SkyActiv-G", "2.0 SkyActiv-G"],
  "Mercedes-Benz": ["1.5 dCi (Renault kaynaklı)", "180", "180 CDI", "200", "200 CDI", "220", "220 CDI", "220 d"],
  Mini: ["1.5", "1.5 D", "1.6", "2.0", "2.0 D", "PHEV (E)"],
  Mitsubishi: ["1.6 DI-D", "2.2 DI-D", "1.6 MIVEC"],
  Nissan: ["1.2 DIG-T", "1.3 DIG-T", "1.5 dCi", "1.6 dCi", "1.6 DIG-T", "e-POWER"],
  Opel: ["1.0 Turbo", "1.2 PureTech", "1.3 CDTI", "1.3 Multijet", "1.4 Turbo", "1.6 BlueHDi", "1.6 CDTI", "1.6 Turbo"],
  Peugeot: ["1.2 PureTech", "1.5 BlueHDi", "1.6 BlueHDi", "1.6 HDi", "1.6 THP", "2.0 HDi"],
  Porsche: ["2.0", "3.0", "3.6"],
  Renault: ["0.9 TCe", "1.2 TCe", "1.3 TCe", "1.5 dCi", "1.6 16V", "1.6 dCi", "Xtronic CVT"],
  Seat: ["1.0 TSI", "1.4 TSI", "1.5 TSI", "1.6 TDI", "2.0 TDI"],
  Skoda: ["1.0 TSI", "1.0 TSI (EA211)", "1.4 TSI", "1.5 TSI", "1.6 TDI", "2.0 TDI"],
  Suzuki: ["1.3 DDiS", "1.4 Boosterjet", "1.0 Boosterjet"],
  Tesla: ["Standard Range", "Long Range", "Performance"],
  "Tofaş": ["1.3 Multijet", "1.4 Fire", "1.6 E-torQ", "1.6 Multijet"],
  Toyota: ["1.4 D-4D", "1.5 (Dynamic Force)", "1.5 Hybrid", "1.6 Valvematic", "1.8 Hybrid", "2.0 D-4D", "2.4 D-4D"],
  Volkswagen: ["1.0 TSI", "1.4 TFSI", "1.4 TSI", "1.5 TSI", "1.6 TDI", "1.9 TDI", "2.0 TDI", "2.0 TFSI", "DQ200 (7 ileri DSG)", "e-TSI (48V mild hybrid)", "EA888 Gen3 (1.4/2.0 TSI)"],
  Volvo: ["D2", "D3", "D4", "D5", "T3", "T4", "T5"],
};

export const CAR_BRANDS: string[] = Object.keys(CAR_MODELS).sort((a, b) =>
  a.localeCompare(b, "tr")
);

export const ALL_MODELS: string[] = Array.from(
  new Set(Object.values(CAR_MODELS).flat())
).sort((a, b) => a.localeCompare(b, "tr"));

export const ALL_ENGINE_CODES: string[] = Array.from(
  new Set(Object.values(ENGINE_CODES).flat())
).sort((a, b) => a.localeCompare(b, "tr"));
