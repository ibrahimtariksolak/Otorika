// BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.
// Kaynak: seed/chronic_issues_seed.json
// Yeniden üretmek için: python -m seed.build_car_tree_v2 --emit
//
// Yapı: marka -> model -> motor -> [ilk yıl, son yıl]
// Web ve mobil aynı kaynaktan üretilir; iki ağaç tanım gereği aynıdır.

/** Motorun üretim yılı aralığı: [ilk, son]. */
export type YearRange = readonly [number, number];

/** marka -> model -> motor -> yıl aralığı */
export type CarTree = Record<string, Record<string, Record<string, YearRange>>>;

export const CAR_TREE: CarTree = {
  "Alfa Romeo": {
    "Giulia": {
      "2.0 JTDm": [
        2016,
        2023
      ]
    },
    "Giulietta": {
      "1.6 JTDm": [
        2010,
        2020
      ]
    },
    "Stelvio": {
      "2.2 JTDm": [
        2017,
        2023
      ]
    }
  },
  "Audi": {
    "A3": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ],
      "1.6 TDI": [
        2013,
        2020
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    },
    "A4": {
      "2.0 TDI": [
        2012,
        2022
      ],
      "2.0 TFSI": [
        2015,
        2022
      ]
    },
    "Q2": {
      "1.0 TSI": [
        2012,
        2019
      ]
    },
    "Q3": {
      "1.4 TFSI": [
        2015,
        2022
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    },
    "Q5": {
      "2.0 TDI": [
        2012,
        2021
      ]
    }
  },
  "BMW": {
    "1 Serisi": {
      "N13": [
        2011,
        2015
      ]
    },
    "3 Serisi": {
      "N47": [
        2007,
        2012
      ]
    },
    "X3": {
      "20d": [
        2014,
        2021
      ]
    },
    "X5": {
      "30d": [
        2013,
        2020
      ]
    }
  },
  "Chevrolet": {
    "Aveo": {
      "1.4": [
        2011,
        2017
      ],
      "1.4 Turbo": [
        2010,
        2020
      ]
    },
    "Captiva": {
      "2.2 VCDi": [
        2011,
        2018
      ]
    },
    "Cruze": {
      "1.4 Turbo": [
        2010,
        2020
      ],
      "1.6": [
        2009,
        2016
      ],
      "1.6 CDTI": [
        2013,
        2021
      ]
    }
  },
  "Citroen": {
    "Berlingo": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ]
    },
    "C-Elysee": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 HDi": [
        2004,
        2016
      ]
    },
    "C3": {
      "1.2 PureTech": [
        2013,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ]
    },
    "C4": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ],
      "1.6 THP": [
        2007,
        2016
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    },
    "C4 Cactus": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ]
    },
    "C5 Aircross": {
      "1.5 BlueHDi": [
        2018,
        2023
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 THP": [
        2007,
        2016
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    }
  },
  "Dacia": {
    "Duster": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Jogger": {
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Logan": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Sandero": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    }
  },
  "Fiat": {
    "500": {
      "1.2 Fire": [
        2007,
        2020
      ],
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Fire": [
        2000,
        2020
      ]
    },
    "Doblo": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.6 Multijet": [
        2010,
        2022
      ]
    },
    "Egea": {
      "1.3 Multijet": [
        2005,
        2023
      ],
      "1.4 Fire": [
        2000,
        2020
      ],
      "1.6 Multijet": [
        2010,
        2023
      ]
    },
    "Egea Cross": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.6 Multijet": [
        2010,
        2022
      ]
    },
    "Linea": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Fire": [
        2000,
        2020
      ]
    },
    "Panda": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Fire": [
        2000,
        2020
      ]
    },
    "Punto": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Fire": [
        2000,
        2020
      ]
    },
    "Tipo": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.6 Multijet": [
        2010,
        2022
      ]
    }
  },
  "Ford": {
    "Courier": {
      "1.6 TDCi": [
        2004,
        2016
      ]
    },
    "Fiesta": {
      "1.6 TDCi": [
        2004,
        2016
      ],
      "PowerShift (DCT)": [
        2010,
        2018
      ]
    },
    "Focus": {
      "1.5 TDCi": [
        2015,
        2021
      ],
      "1.6 TDCi": [
        2004,
        2016
      ]
    },
    "Kuga": {
      "1.5 EcoBoost": [
        2016,
        2022
      ]
    },
    "Ranger": {
      "2.0 TDCi": [
        2019,
        2024
      ]
    }
  },
  "Honda": {
    "CR-V": {
      "1.5 VTEC Turbo": [
        2017,
        2023
      ]
    },
    "Civic": {
      "1.6 i-DTEC": [
        2012,
        2020
      ]
    },
    "Jazz": {
      "1.4 i-VTEC": [
        2008,
        2019
      ]
    }
  },
  "Hyundai": {
    "Bayon": {
      "1.0 T-GDI": [
        2021,
        2025
      ]
    },
    "Elantra": {
      "1.6 GDI": [
        2016,
        2023
      ]
    },
    "Tucson": {
      "1.6 CRDi": [
        2015,
        2022
      ]
    },
    "i20": {
      "1.6 CRDi": [
        2011,
        2020
      ]
    }
  },
  "Jeep": {
    "Compass": {
      "1.6 MultiJet": [
        2010,
        2022
      ],
      "2.0 MultiJet": [
        2017,
        2023
      ]
    },
    "Grand Cherokee": {
      "3.0 MultiJet": [
        2011,
        2021
      ]
    },
    "Renegade": {
      "1.6 MultiJet": [
        2010,
        2022
      ]
    }
  },
  "Kia": {
    "Ceed": {
      "1.4 CRDi": [
        2012,
        2019
      ]
    },
    "Sorento": {
      "2.2 CRDi": [
        2015,
        2023
      ]
    },
    "Sportage": {
      "1.6 CRDi": [
        2016,
        2022
      ]
    }
  },
  "Land Rover": {
    "Defender": {
      "3.0 D": [
        2020,
        2025
      ]
    },
    "Discovery Sport": {
      "2.0 D": [
        2015,
        2022
      ]
    },
    "Range Rover Evoque": {
      "2.0 D": [
        2011,
        2020
      ]
    }
  },
  "Mazda": {
    "3": {
      "1.5 SkyActiv-D": [
        2013,
        2019
      ]
    },
    "CX-5": {
      "2.2 SkyActiv-D": [
        2012,
        2021
      ]
    }
  },
  "Mercedes-Benz": {
    "A Serisi": {
      "1.5 dCi (Renault kaynaklı)": [
        2016,
        2022
      ],
      "180 CDI": [
        2005,
        2022
      ]
    },
    "C Serisi": {
      "220 CDI": [
        2014,
        2021
      ]
    },
    "GLC": {
      "220 d": [
        2015,
        2022
      ]
    }
  },
  "Mini": {
    "Clubman": {
      "1.6": [
        2007,
        2016
      ]
    },
    "Cooper": {
      "1.5 D": [
        2014,
        2021
      ],
      "1.6": [
        2007,
        2016
      ]
    },
    "Countryman": {
      "1.6": [
        2007,
        2016
      ],
      "PHEV (E)": [
        2017,
        2023
      ]
    }
  },
  "Mitsubishi": {
    "ASX": {
      "1.6 DI-D": [
        2012,
        2020
      ]
    },
    "Outlander": {
      "2.2 DI-D": [
        2013,
        2021
      ]
    }
  },
  "Nissan": {
    "Juke": {
      "1.3 DIG-T": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Micra": {
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Note": {
      "e-POWER": [
        2016,
        2023
      ]
    },
    "Qashqai": {
      "1.3 DIG-T": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ],
      "1.6 dCi": [
        2010,
        2021
      ]
    },
    "X-Trail": {
      "1.6 dCi": [
        2014,
        2021
      ]
    }
  },
  "Opel": {
    "Astra": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Turbo": [
        2010,
        2020
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 CDTI": [
        2010,
        2021
      ],
      "1.6 Turbo": [
        2010,
        2018
      ]
    },
    "Combo": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.6 CDTI": [
        2013,
        2021
      ]
    },
    "Corsa": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.3 CDTI": [
        2010,
        2019
      ],
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Turbo": [
        2010,
        2020
      ]
    },
    "Crossland": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 CDTI": [
        2013,
        2021
      ]
    },
    "Grandland": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ]
    },
    "Insignia": {
      "1.4 Turbo": [
        2010,
        2020
      ],
      "1.6 CDTI": [
        2013,
        2021
      ]
    },
    "Mokka": {
      "1.3 Multijet": [
        2005,
        2021
      ],
      "1.4 Turbo": [
        2010,
        2020
      ],
      "1.6 CDTI": [
        2013,
        2021
      ]
    }
  },
  "Peugeot": {
    "2008": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 THP": [
        2007,
        2019
      ]
    },
    "208": {
      "1.2 PureTech": [
        2013,
        2023
      ]
    },
    "3008": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.5 BlueHDi": [
        2017,
        2023
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ],
      "1.6 THP": [
        2007,
        2016
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    },
    "301": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 HDi": [
        2004,
        2016
      ]
    },
    "308": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ],
      "1.6 THP": [
        2007,
        2016
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    },
    "5008": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    },
    "508": {
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 THP": [
        2007,
        2016
      ],
      "2.0 HDi": [
        2009,
        2020
      ]
    },
    "Partner": {
      "1.2 PureTech": [
        2013,
        2022
      ],
      "1.6 BlueHDi": [
        2014,
        2023
      ],
      "1.6 HDi": [
        2004,
        2016
      ]
    }
  },
  "Porsche": {
    "Cayenne": {
      "3.0": [
        2010,
        2020
      ]
    },
    "Macan": {
      "2.0": [
        2014,
        2021
      ]
    }
  },
  "Renault": {
    "Captur": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Clio": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Duster": {
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Kadjar": {
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ],
      "Xtronic CVT": [
        2015,
        2021
      ]
    },
    "Megane": {
      "0.9 TCe": [
        2012,
        2021
      ],
      "1.3 TCe": [
        2018,
        2024
      ],
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Symbol": {
      "1.5 dCi": [
        2005,
        2022
      ]
    },
    "Taliant": {
      "1.5 dCi": [
        2005,
        2022
      ]
    }
  },
  "Seat": {
    "Arona": {
      "1.0 TSI": [
        2012,
        2019
      ]
    },
    "Ateca": {
      "1.5 TSI": [
        2017,
        2023
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    },
    "Ibiza": {
      "1.0 TSI": [
        2012,
        2023
      ]
    },
    "Leon": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ],
      "1.6 TDI": [
        2013,
        2020
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    }
  },
  "Skoda": {
    "Fabia": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.0 TSI (EA211)": [
        2014,
        2018
      ]
    },
    "Kamiq": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ]
    },
    "Karoq": {
      "1.5 TSI": [
        2017,
        2023
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    },
    "Octavia": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ],
      "2.0 TDI": [
        2012,
        2022
      ]
    },
    "Scala": {
      "1.0 TSI": [
        2012,
        2019
      ]
    },
    "Superb": {
      "2.0 TDI": [
        2012,
        2022
      ]
    }
  },
  "Suzuki": {
    "S-Cross": {
      "1.3 DDiS": [
        2005,
        2021
      ]
    },
    "Swift": {
      "1.0 Boosterjet": [
        2017,
        2023
      ]
    },
    "Vitara": {
      "1.3 DDiS": [
        2005,
        2022
      ]
    }
  },
  "Tofaş": {
    "Doğan": {
      "1.4 Fire": [
        2000,
        2020
      ],
      "1.6 E-torQ": [
        1986,
        2006
      ]
    },
    "Kartal": {
      "1.4 Fire": [
        2000,
        2020
      ],
      "1.6 E-torQ": [
        1990,
        2005
      ]
    },
    "Şahin": {
      "1.4 Fire": [
        2000,
        2020
      ],
      "1.6 E-torQ": [
        1990,
        2005
      ]
    }
  },
  "Toyota": {
    "C-HR": {
      "1.8 Hybrid": [
        2016,
        2023
      ]
    },
    "Corolla": {
      "1.5 (Dynamic Force)": [
        2019,
        2024
      ]
    },
    "Hilux": {
      "2.4 D-4D": [
        2015,
        2023
      ]
    }
  },
  "Volkswagen": {
    "Caddy": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "2.0 TDI": [
        2010,
        2022
      ]
    },
    "Golf": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ],
      "2.0 TDI": [
        2012,
        2022
      ],
      "EA888 Gen3 (1.4/2.0 TSI)": [
        2012,
        2019
      ]
    },
    "Jetta": {
      "1.0 TSI": [
        2012,
        2019
      ]
    },
    "Passat": {
      "2.0 TDI": [
        2011,
        2022
      ]
    },
    "Polo": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "DQ200 (7 ileri DSG)": [
        2010,
        2020
      ]
    },
    "T-Roc": {
      "1.0 TSI": [
        2012,
        2019
      ],
      "1.5 TSI": [
        2017,
        2023
      ]
    },
    "Tiguan": {
      "1.5 TSI": [
        2017,
        2023
      ],
      "2.0 TDI": [
        2012,
        2022
      ],
      "e-TSI (48V mild hybrid)": [
        2020,
        2024
      ]
    }
  },
  "Volvo": {
    "S60": {
      "D2": [
        2004,
        2016
      ],
      "D3": [
        2010,
        2018
      ]
    },
    "XC60": {
      "D4": [
        2013,
        2021
      ]
    }
  }
} as CarTree;

export const TREE_BRANDS: string[] = Object.keys(CAR_TREE);

export function modelsOf(brand: string): string[] {
  return Object.keys(CAR_TREE[brand] ?? {});
}

export function enginesOf(brand: string, model: string): string[] {
  return Object.keys(CAR_TREE[brand]?.[model] ?? {});
}

/** Motorun üretim yılları -- yeniden eskiye. Bilinmiyorsa boş dizi. */
export function yearsOf(brand: string, model: string, engine: string): number[] {
  const range = CAR_TREE[brand]?.[model]?.[engine];
  if (!range) return [];
  const [from, to] = range;
  return Array.from({ length: to - from + 1 }, (_, i) => to - i);
}
