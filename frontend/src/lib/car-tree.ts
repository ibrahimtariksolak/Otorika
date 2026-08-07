// BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.
// Kaynak: seed/chronic_issues*.json (tüm veri kaynakları)
// Yeniden üretmek için: python -m seed.build_car_tree_v2 --emit
//
// Yapı: marka -> model -> { years: [ilk, son], engines: { motor: [ilk, son] } }
// Web ve mobil aynı kaynaktan üretilir; iki ağaç tanım gereği aynıdır.

/** Üretim yılı aralığı: [ilk, son]. */
export type YearRange = readonly [number, number];

export interface ModelEntry {
  /** Modelin tamamı için bilinen yıl aralığı. */
  years: YearRange;
  /**
   * Motor seçenekleri. BOŞ OLABİLİR: motor adları yalnızca editoryal
   * seed'den gelir, çünkü NHTSA'nın motor alanı ABD donanım adı taşır
   * ("SD", "SPORT", "1500"). Boşsa arayüz motor alanını serbest bırakmalı.
   */
  engines: Record<string, YearRange>;
}

/** marka -> model -> { years, engines } */
export type CarTree = Record<string, Record<string, ModelEntry>>;

export const CAR_TREE: CarTree = {
  "Alfa Romeo": {
    "Giulia": {
      "years": [
        2016,
        2024
      ],
      "engines": {
        "2.0 JTDm": [
          2016,
          2023
        ]
      }
    },
    "Giulietta": {
      "years": [
        2010,
        2020
      ],
      "engines": {
        "1.6 JTDm": [
          2010,
          2020
        ]
      }
    },
    "Stelvio": {
      "years": [
        2017,
        2024
      ],
      "engines": {
        "2.2 JTDm": [
          2017,
          2023
        ]
      }
    },
    "Tonale": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    }
  },
  "Aston Martin": {
    "DB9": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "V8": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    }
  },
  "Audi": {
    "A3": {
      "years": [
        2008,
        2024
      ],
      "engines": {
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
    "A4": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "2.0 TDI": [
          2012,
          2022
        ],
        "2.0 TFSI": [
          2015,
          2022
        ]
      }
    },
    "A5": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "A6": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "A7": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "A8": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "Allroad": {
      "years": [
        2013,
        2017
      ],
      "engines": {}
    },
    "E-Tron": {
      "years": [
        2019,
        2023
      ],
      "engines": {}
    },
    "Q2": {
      "years": [
        2012,
        2019
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ]
      }
    },
    "Q3": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.4 TFSI": [
          2015,
          2022
        ],
        "2.0 TDI": [
          2012,
          2022
        ]
      }
    },
    "Q4": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Q5": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "2.0 TDI": [
          2012,
          2021
        ]
      }
    },
    "Q7": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "Q8": {
      "years": [
        2019,
        2024
      ],
      "engines": {}
    },
    "RS": {
      "years": [
        2013,
        2022
      ],
      "engines": {}
    },
    "RS5": {
      "years": [
        2013,
        2015
      ],
      "engines": {}
    },
    "S3": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "S4": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "S5": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "S6": {
      "years": [
        2013,
        2022
      ],
      "engines": {}
    },
    "S7": {
      "years": [
        2013,
        2021
      ],
      "engines": {}
    },
    "S8": {
      "years": [
        2013,
        2021
      ],
      "engines": {}
    },
    "SQ5": {
      "years": [
        2013,
        2024
      ],
      "engines": {}
    },
    "SQ7": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "SQ8": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "TT": {
      "years": [
        2016,
        2016
      ],
      "engines": {}
    }
  },
  "BMW": {
    "1 Series": {
      "years": [
        2013,
        2013
      ],
      "engines": {}
    },
    "1 Serisi": {
      "years": [
        2011,
        2015
      ],
      "engines": {
        "N13": [
          2011,
          2015
        ]
      }
    },
    "128I": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "135I": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "228I": {
      "years": [
        2014,
        2023
      ],
      "engines": {}
    },
    "230I": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "3 Series": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "3 Serisi": {
      "years": [
        2007,
        2012
      ],
      "engines": {
        "N47": [
          2007,
          2012
        ]
      }
    },
    "320I": {
      "years": [
        2012,
        2018
      ],
      "engines": {}
    },
    "320XI": {
      "years": [
        2013,
        2014
      ],
      "engines": {}
    },
    "328": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "328D": {
      "years": [
        2014,
        2018
      ],
      "engines": {}
    },
    "328I": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "328XD": {
      "years": [
        2014,
        2014
      ],
      "engines": {}
    },
    "328XI": {
      "years": [
        2013,
        2016
      ],
      "engines": {}
    },
    "330E": {
      "years": [
        2016,
        2024
      ],
      "engines": {}
    },
    "330I": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "335I": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "335XI": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "340I": {
      "years": [
        2016,
        2023
      ],
      "engines": {}
    },
    "428I": {
      "years": [
        2014,
        2016
      ],
      "engines": {}
    },
    "430I": {
      "years": [
        2017,
        2023
      ],
      "engines": {}
    },
    "435I": {
      "years": [
        2014,
        2016
      ],
      "engines": {}
    },
    "435XI": {
      "years": [
        2014,
        2016
      ],
      "engines": {}
    },
    "440I": {
      "years": [
        2017,
        2019
      ],
      "engines": {}
    },
    "5 Series": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "5 Serisi": {
      "years": [
        2017,
        2023
      ],
      "engines": {}
    },
    "528I": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "528XI": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "530E": {
      "years": [
        2018,
        2023
      ],
      "engines": {}
    },
    "530I": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "535D": {
      "years": [
        2014,
        2016
      ],
      "engines": {}
    },
    "535I": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "535XI": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "540I": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "550I": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "640I": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    },
    "650I": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "740I": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "740LI": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "750I": {
      "years": [
        2012,
        2020
      ],
      "engines": {}
    },
    "750IX": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "750LI": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "750LXI": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "760I": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "840I": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "850I": {
      "years": [
        2019,
        2019
      ],
      "engines": {}
    },
    "Activehybrid": {
      "years": [
        2013,
        2013
      ],
      "engines": {}
    },
    "C600": {
      "years": [
        2013,
        2016
      ],
      "engines": {}
    },
    "C650": {
      "years": [
        2013,
        2020
      ],
      "engines": {}
    },
    "F700": {
      "years": [
        2013,
        2014
      ],
      "engines": {}
    },
    "F800": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "G": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "G650GS": {
      "years": [
        2013,
        2016
      ],
      "engines": {}
    },
    "I3": {
      "years": [
        2014,
        2019
      ],
      "engines": {}
    },
    "I4": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "I5": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "I7": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "I8": {
      "years": [
        2015,
        2020
      ],
      "engines": {}
    },
    "Ix": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "K": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "K1600B": {
      "years": [
        2018,
        2019
      ],
      "engines": {}
    },
    "M2": {
      "years": [
        2016,
        2020
      ],
      "engines": {}
    },
    "M235I": {
      "years": [
        2014,
        2022
      ],
      "engines": {}
    },
    "M240I": {
      "years": [
        2017,
        2022
      ],
      "engines": {}
    },
    "M3": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "M340I": {
      "years": [
        2020,
        2022
      ],
      "engines": {}
    },
    "M4": {
      "years": [
        2015,
        2021
      ],
      "engines": {}
    },
    "M5": {
      "years": [
        2013,
        2021
      ],
      "engines": {}
    },
    "M550I": {
      "years": [
        2018,
        2023
      ],
      "engines": {}
    },
    "M6": {
      "years": [
        2013,
        2017
      ],
      "engines": {}
    },
    "R": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "R1200": {
      "years": [
        2013,
        2018
      ],
      "engines": {}
    },
    "R1250": {
      "years": [
        2019,
        2019
      ],
      "engines": {}
    },
    "S": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "X1": {
      "years": [
        2013,
        2024
      ],
      "engines": {}
    },
    "X2": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "X3": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "20d": [
          2014,
          2021
        ]
      }
    },
    "X4": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "X5": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "30d": [
          2013,
          2020
        ]
      }
    },
    "X6": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "X7": {
      "years": [
        2019,
        2024
      ],
      "engines": {}
    },
    "XM": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "Z4": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    }
  },
  "Bentley": {
    "Bentayga": {
      "years": [
        2017,
        2018
      ],
      "engines": {}
    }
  },
  "Chevrolet": {
    "3500": {
      "years": [
        2018,
        2022
      ],
      "engines": {}
    },
    "Avalanche": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "Aveo": {
      "years": [
        2010,
        2020
      ],
      "engines": {
        "1.4": [
          2011,
          2017
        ],
        "1.4 Turbo": [
          2010,
          2020
        ]
      }
    },
    "Blazer": {
      "years": [
        2019,
        2024
      ],
      "engines": {}
    },
    "Blazer Ev": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Bolt Euv": {
      "years": [
        2022,
        2023
      ],
      "engines": {}
    },
    "Bolt Ev": {
      "years": [
        2017,
        2023
      ],
      "engines": {}
    },
    "Camaro": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Caprice": {
      "years": [
        2013,
        2014
      ],
      "engines": {}
    },
    "Captiva": {
      "years": [
        2011,
        2018
      ],
      "engines": {
        "2.2 VCDi": [
          2011,
          2018
        ]
      }
    },
    "Cheverolet": {
      "years": [
        2014,
        2017
      ],
      "engines": {}
    },
    "City": {
      "years": [
        2015,
        2018
      ],
      "engines": {}
    },
    "Colorado": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Corvette": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Cruze": {
      "years": [
        2009,
        2021
      ],
      "engines": {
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
    "Equinox": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Express": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Impala": {
      "years": [
        2012,
        2020
      ],
      "engines": {}
    },
    "Malibu": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "N300": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "S10": {
      "years": [
        2016,
        2018
      ],
      "engines": {}
    },
    "Silverado": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Spark": {
      "years": [
        2013,
        2022
      ],
      "engines": {}
    },
    "Suburban": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Tahoe": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Trailblazer": {
      "years": [
        2014,
        2024
      ],
      "engines": {}
    },
    "Traverse": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Trax": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "Volt": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    }
  },
  "Citroen": {
    "Berlingo": {
      "years": [
        2004,
        2023
      ],
      "engines": {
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
    "C-Elysee": {
      "years": [
        2004,
        2022
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2022
        ],
        "1.6 HDi": [
          2004,
          2016
        ]
      }
    },
    "C3": {
      "years": [
        2004,
        2023
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2023
        ],
        "1.6 HDi": [
          2004,
          2016
        ]
      }
    },
    "C3 Aircross": {
      "years": [
        2023,
        2026
      ],
      "engines": {}
    },
    "C4": {
      "years": [
        2004,
        2023
      ],
      "engines": {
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
      }
    },
    "C4 Cactus": {
      "years": [
        2013,
        2023
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2022
        ],
        "1.6 BlueHDi": [
          2014,
          2023
        ]
      }
    },
    "C5 Aircross": {
      "years": [
        2007,
        2023
      ],
      "engines": {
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
    }
  },
  "Dacia": {
    "Duster": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Jogger": {
      "years": [
        2005,
        2024
      ],
      "engines": {
        "1.3 TCe": [
          2018,
          2024
        ],
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    },
    "Logan": {
      "years": [
        2005,
        2022
      ],
      "engines": {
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
    "Sandero": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "0.9 TCe": [
          2012,
          2021
        ],
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    }
  },
  "Ferrari": {
    "488": {
      "years": [
        2016,
        2018
      ],
      "engines": {}
    }
  },
  "Fiat": {
    "124": {
      "years": [
        2017,
        2020
      ],
      "engines": {}
    },
    "500": {
      "years": [
        2000,
        2022
      ],
      "engines": {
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
      }
    },
    "500E": {
      "years": [
        2013,
        2024
      ],
      "engines": {}
    },
    "500L": {
      "years": [
        2014,
        2017
      ],
      "engines": {}
    },
    "500X": {
      "years": [
        2016,
        2022
      ],
      "engines": {}
    },
    "Doblo": {
      "years": [
        2005,
        2022
      ],
      "engines": {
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
    "Egea": {
      "years": [
        2000,
        2023
      ],
      "engines": {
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
      }
    },
    "Egea Cross": {
      "years": [
        2005,
        2022
      ],
      "engines": {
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
    "Linea": {
      "years": [
        2000,
        2021
      ],
      "engines": {
        "1.3 Multijet": [
          2005,
          2021
        ],
        "1.4 Fire": [
          2000,
          2020
        ]
      }
    },
    "Panda": {
      "years": [
        2000,
        2021
      ],
      "engines": {
        "1.3 Multijet": [
          2005,
          2021
        ],
        "1.4 Fire": [
          2000,
          2020
        ]
      }
    },
    "Punto": {
      "years": [
        2000,
        2022
      ],
      "engines": {
        "1.3 Multijet": [
          2005,
          2021
        ],
        "1.4 Fire": [
          2000,
          2020
        ]
      }
    },
    "Tipo": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.3 Multijet": [
          2005,
          2021
        ],
        "1.6 Multijet": [
          2010,
          2022
        ]
      }
    }
  },
  "Ford": {
    "Bronco": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "Bronco Sport": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "C-Max": {
      "years": [
        2013,
        2018
      ],
      "engines": {}
    },
    "Courier": {
      "years": [
        2004,
        2023
      ],
      "engines": {
        "1.6 TDCi": [
          2004,
          2016
        ]
      }
    },
    "E-150": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "E-250": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "E-350": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "E-450": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Econoline": {
      "years": [
        2016,
        2019
      ],
      "engines": {}
    },
    "Ecosport": {
      "years": [
        2018,
        2022
      ],
      "engines": {}
    },
    "Edge": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Expedition": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Explorer": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-150": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-250": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-350": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-450": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-53": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-550": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "F-59": {
      "years": [
        2014,
        2022
      ],
      "engines": {}
    },
    "F-650": {
      "years": [
        2015,
        2023
      ],
      "engines": {}
    },
    "F-750": {
      "years": [
        2017,
        2021
      ],
      "engines": {}
    },
    "F53": {
      "years": [
        2018,
        2021
      ],
      "engines": {}
    },
    "Fiesta": {
      "years": [
        2004,
        2019
      ],
      "engines": {
        "1.6 TDCi": [
          2004,
          2016
        ],
        "PowerShift (DCT)": [
          2010,
          2018
        ]
      }
    },
    "Flex": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    },
    "Focus": {
      "years": [
        2004,
        2021
      ],
      "engines": {
        "1.5 TDCi": [
          2015,
          2021
        ],
        "1.6 TDCi": [
          2004,
          2016
        ]
      }
    },
    "Kuga": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.5 EcoBoost": [
          2016,
          2022
        ]
      }
    },
    "Maverick": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Mondeo": {
      "years": [
        2012,
        2020
      ],
      "engines": {}
    },
    "Mustang": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Mustang Mach": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "Police": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "Ranger": {
      "years": [
        2014,
        2024
      ],
      "engines": {
        "2.0 TDCi": [
          2019,
          2024
        ]
      }
    },
    "Redundant": {
      "years": [
        2013,
        2015
      ],
      "engines": {}
    },
    "Taurus": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    },
    "Transit": {
      "years": [
        2014,
        2024
      ],
      "engines": {}
    }
  },
  "Honda": {
    "ADV160": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Accord": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "CB300F": {
      "years": [
        2015,
        2016
      ],
      "engines": {}
    },
    "CBR250R": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "CBR300R": {
      "years": [
        2015,
        2017
      ],
      "engines": {}
    },
    "CBR600RR": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    },
    "CMX1100": {
      "years": [
        2021,
        2023
      ],
      "engines": {}
    },
    "CR-V": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.5 VTEC Turbo": [
          2017,
          2023
        ]
      }
    },
    "CR-Z": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "CRF1000": {
      "years": [
        2019,
        2019
      ],
      "engines": {}
    },
    "CRF1000A": {
      "years": [
        2018,
        2018
      ],
      "engines": {}
    },
    "CRF1000D": {
      "years": [
        2017,
        2018
      ],
      "engines": {}
    },
    "CRF1100": {
      "years": [
        2020,
        2022
      ],
      "engines": {}
    },
    "CRF1100A": {
      "years": [
        2020,
        2020
      ],
      "engines": {}
    },
    "CRF1100D4": {
      "years": [
        2020,
        2020
      ],
      "engines": {}
    },
    "CRF250L": {
      "years": [
        2014,
        2014
      ],
      "engines": {}
    },
    "CTX700": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "Civic": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 i-DTEC": [
          2012,
          2020
        ]
      }
    },
    "Clarity": {
      "years": [
        2017,
        2021
      ],
      "engines": {}
    },
    "Crosstour": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "GL1800": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "GL1800A": {
      "years": [
        2013,
        2013
      ],
      "engines": {}
    },
    "GROM125": {
      "years": [
        2014,
        2023
      ],
      "engines": {}
    },
    "HR-V": {
      "years": [
        2016,
        2024
      ],
      "engines": {}
    },
    "Insight": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Jazz": {
      "years": [
        2008,
        2020
      ],
      "engines": {
        "1.4 i-VTEC": [
          2008,
          2019
        ]
      }
    },
    "NC700X": {
      "years": [
        2013,
        2014
      ],
      "engines": {}
    },
    "Odyssey": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Passport": {
      "years": [
        2019,
        2024
      ],
      "engines": {}
    },
    "Pilot": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Prologue": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Ridgeline": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    }
  },
  "Hyundai": {
    "Accent": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Azera": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Bayon": {
      "years": [
        2020,
        2025
      ],
      "engines": {
        "1.0 T-GDI": [
          2021,
          2025
        ]
      }
    },
    "Elantra": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 GDI": [
          2016,
          2023
        ]
      }
    },
    "Equus": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "Genesis": {
      "years": [
        2012,
        2018
      ],
      "engines": {}
    },
    "Genesis Coupe": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "Ioniq": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "Kona": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "Nexo": {
      "years": [
        2019,
        2023
      ],
      "engines": {}
    },
    "Palisade": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "Santa Cruz": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Santa Fe": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Sonata": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Tucson": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 CRDi": [
          2015,
          2022
        ]
      }
    },
    "Veloster": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Veracruz": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "i20": {
      "years": [
        2011,
        2020
      ],
      "engines": {
        "1.6 CRDi": [
          2011,
          2020
        ]
      }
    }
  },
  "Jeep": {
    "Cherokee": {
      "years": [
        2014,
        2023
      ],
      "engines": {}
    },
    "Compass": {
      "years": [
        2010,
        2024
      ],
      "engines": {
        "1.6 MultiJet": [
          2010,
          2022
        ],
        "2.0 MultiJet": [
          2017,
          2023
        ]
      }
    },
    "Gladiator": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "Grand Cherokee": {
      "years": [
        2011,
        2024
      ],
      "engines": {
        "3.0 MultiJet": [
          2011,
          2021
        ]
      }
    },
    "Grand Wagoneer": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Liberty": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "Patriot": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Renegade": {
      "years": [
        2010,
        2023
      ],
      "engines": {
        "1.6 MultiJet": [
          2010,
          2022
        ]
      }
    },
    "Wagoneer": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Wrangler": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    }
  },
  "Kia": {
    "Cadenza": {
      "years": [
        2014,
        2019
      ],
      "engines": {}
    },
    "Carnival": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Ceed": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.4 CRDi": [
          2012,
          2019
        ]
      }
    },
    "EV6": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "EV9": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "K5": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "K900": {
      "years": [
        2015,
        2019
      ],
      "engines": {}
    },
    "Niro": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "Optima": {
      "years": [
        2012,
        2020
      ],
      "engines": {}
    },
    "Rio": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "Sedona": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "Sorento": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "2.2 CRDi": [
          2015,
          2023
        ]
      }
    },
    "Soul": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Sportage": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 CRDi": [
          2016,
          2022
        ]
      }
    },
    "Stinger": {
      "years": [
        2018,
        2023
      ],
      "engines": {}
    },
    "Stonic": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "Telluride": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    }
  },
  "Land Rover": {
    "Defender": {
      "years": [
        2020,
        2025
      ],
      "engines": {
        "3.0 D": [
          2020,
          2025
        ]
      }
    },
    "Discovery": {
      "years": [
        2016,
        2024
      ],
      "engines": {}
    },
    "Discovery Sport": {
      "years": [
        2015,
        2023
      ],
      "engines": {
        "2.0 D": [
          2015,
          2022
        ]
      }
    },
    "LR2": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "LR4": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "Range Rover": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Range Rover Evoque": {
      "years": [
        2011,
        2020
      ],
      "engines": {
        "2.0 D": [
          2011,
          2020
        ]
      }
    }
  },
  "Lexus": {
    "CT": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "ES350": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Es": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "GS": {
      "years": [
        2013,
        2019
      ],
      "engines": {}
    },
    "GX": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "GX460": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "IS200T": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "Is": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "LC": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "LS": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "LS460": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "LX": {
      "years": [
        2013,
        2024
      ],
      "engines": {}
    },
    "LX570": {
      "years": [
        2013,
        2018
      ],
      "engines": {}
    },
    "NX": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "NX200T": {
      "years": [
        2015,
        2017
      ],
      "engines": {}
    },
    "NX300": {
      "years": [
        2018,
        2020
      ],
      "engines": {}
    },
    "RC": {
      "years": [
        2015,
        2022
      ],
      "engines": {}
    },
    "RX": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "RX350": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "RZ": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "TX": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Ux": {
      "years": [
        2019,
        2022
      ],
      "engines": {}
    }
  },
  "Maserati": {
    "Ghibli": {
      "years": [
        2014,
        2020
      ],
      "engines": {}
    },
    "Grecale": {
      "years": [
        2023,
        2023
      ],
      "engines": {}
    },
    "Levante": {
      "years": [
        2017,
        2020
      ],
      "engines": {}
    },
    "Quattroporte": {
      "years": [
        2014,
        2023
      ],
      "engines": {}
    }
  },
  "Mazda": {
    "3": {
      "years": [
        2013,
        2019
      ],
      "engines": {
        "1.5 SkyActiv-D": [
          2013,
          2019
        ]
      }
    },
    "CX-3": {
      "years": [
        2014,
        2021
      ],
      "engines": {}
    },
    "CX-30": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "CX-5": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "2.2 SkyActiv-D": [
          2012,
          2021
        ]
      }
    },
    "CX-50": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "CX-7": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "CX-9": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "CX-90": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "MAZDA2": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "MAZDA3": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "MAZDA5": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "MAZDA6": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "MAZDASPEED3": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "MX-5": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    }
  },
  "Mercedes-Benz": {
    "A": {
      "years": [
        2019,
        2022
      ],
      "engines": {}
    },
    "A Serisi": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.5 dCi (Renault kaynaklı)": [
          2016,
          2022
        ],
        "180 CDI": [
          2005,
          2022
        ]
      }
    },
    "Amg": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "B": {
      "years": [
        2014,
        2017
      ],
      "engines": {}
    },
    "C": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "C Serisi": {
      "years": [
        2014,
        2021
      ],
      "engines": {
        "220 CDI": [
          2014,
          2021
        ]
      }
    },
    "C200": {
      "years": [
        2015,
        2015
      ],
      "engines": {}
    },
    "C204": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "C204.9": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "C250": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "C300": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "C350": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "C350E": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "C400": {
      "years": [
        2015,
        2015
      ],
      "engines": {}
    },
    "C450": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "CLA250": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "CLS": {
      "years": [
        2019,
        2023
      ],
      "engines": {}
    },
    "CLS400": {
      "years": [
        2015,
        2015
      ],
      "engines": {}
    },
    "CLS550": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "Cla": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "E": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "E250": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "E300": {
      "years": [
        2017,
        2017
      ],
      "engines": {}
    },
    "E350": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "E400": {
      "years": [
        2015,
        2017
      ],
      "engines": {}
    },
    "E43": {
      "years": [
        2018,
        2018
      ],
      "engines": {}
    },
    "E550": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "EQS450": {
      "years": [
        2023,
        2023
      ],
      "engines": {}
    },
    "EQS450+": {
      "years": [
        2023,
        2023
      ],
      "engines": {}
    },
    "EQS580": {
      "years": [
        2023,
        2023
      ],
      "engines": {}
    },
    "Eqb": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Eqe": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "Eqs": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "G": {
      "years": [
        2019,
        2021
      ],
      "engines": {}
    },
    "GL350": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "GL450": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "GL550": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "GL63": {
      "years": [
        2014,
        2015
      ],
      "engines": {}
    },
    "GLB": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "GLC": {
      "years": [
        2015,
        2024
      ],
      "engines": {
        "220 d": [
          2015,
          2022
        ]
      }
    },
    "GLC300": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "GLE300D": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "GLE350": {
      "years": [
        2016,
        2017
      ],
      "engines": {}
    },
    "GLE350D": {
      "years": [
        2016,
        2016
      ],
      "engines": {}
    },
    "GLE450": {
      "years": [
        2016,
        2016
      ],
      "engines": {}
    },
    "GLK250": {
      "years": [
        2013,
        2015
      ],
      "engines": {}
    },
    "GLK350": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "GLS": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "GLS450": {
      "years": [
        2017,
        2021
      ],
      "engines": {}
    },
    "Gla": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "Gle": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "ML250": {
      "years": [
        2015,
        2015
      ],
      "engines": {}
    },
    "ML350": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    },
    "Metris": {
      "years": [
        2016,
        2023
      ],
      "engines": {}
    },
    "R350": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "Redundant": {
      "years": [
        2023,
        2023
      ],
      "engines": {}
    },
    "S": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "S350": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "S550": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "S560": {
      "years": [
        2018,
        2019
      ],
      "engines": {}
    },
    "SL550": {
      "years": [
        2013,
        2017
      ],
      "engines": {}
    },
    "SLK250": {
      "years": [
        2013,
        2015
      ],
      "engines": {}
    },
    "SLK350": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "Sprinter": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    }
  },
  "Mini": {
    "Clubman": {
      "years": [
        2007,
        2024
      ],
      "engines": {
        "1.6": [
          2007,
          2016
        ]
      }
    },
    "Cooper": {
      "years": [
        2007,
        2024
      ],
      "engines": {
        "1.5 D": [
          2014,
          2021
        ],
        "1.6": [
          2007,
          2016
        ]
      }
    },
    "Countryman": {
      "years": [
        2007,
        2024
      ],
      "engines": {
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
    "JCW": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    }
  },
  "Mitsubishi": {
    "ASX": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 DI-D": [
          2012,
          2020
        ]
      }
    },
    "Eclipse": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Galant": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "I-Miev": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Lancer": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Outlander": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "2.2 DI-D": [
          2013,
          2021
        ]
      }
    },
    "Space Star": {
      "years": [
        2014,
        2024
      ],
      "engines": {}
    }
  },
  "Nissan": {
    "370Z": {
      "years": [
        2012,
        2018
      ],
      "engines": {}
    },
    "Altima": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Ariya": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "Armada": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Cube": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "Juke": {
      "years": [
        2005,
        2024
      ],
      "engines": {
        "1.3 DIG-T": [
          2018,
          2024
        ],
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    },
    "Kicks": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "Leaf": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Maxima": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Micra": {
      "years": [
        2005,
        2024
      ],
      "engines": {
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    },
    "Murano": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "NV": {
      "years": [
        2012,
        2021
      ],
      "engines": {}
    },
    "NV200": {
      "years": [
        2013,
        2021
      ],
      "engines": {}
    },
    "NV3500": {
      "years": [
        2017,
        2017
      ],
      "engines": {}
    },
    "Navara": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Note": {
      "years": [
        2016,
        2023
      ],
      "engines": {
        "e-POWER": [
          2016,
          2023
        ]
      }
    },
    "Pathfinder": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Qashqai": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Quest": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Redundant": {
      "years": [
        2013,
        2023
      ],
      "engines": {}
    },
    "Sentra": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Titan": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "X-Trail": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.6 dCi": [
          2014,
          2021
        ]
      }
    },
    "Xterra": {
      "years": [
        2012,
        2015
      ],
      "engines": {}
    }
  },
  "Opel": {
    "Astra": {
      "years": [
        2005,
        2023
      ],
      "engines": {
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
      }
    },
    "Combo": {
      "years": [
        2005,
        2022
      ],
      "engines": {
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
      }
    },
    "Corsa": {
      "years": [
        2005,
        2022
      ],
      "engines": {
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
      }
    },
    "Crossland": {
      "years": [
        2013,
        2023
      ],
      "engines": {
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
      }
    },
    "Grandland": {
      "years": [
        2013,
        2023
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2022
        ],
        "1.6 BlueHDi": [
          2014,
          2023
        ]
      }
    },
    "Insignia": {
      "years": [
        2010,
        2021
      ],
      "engines": {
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
    "Mokka": {
      "years": [
        2005,
        2021
      ],
      "engines": {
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
    }
  },
  "Peugeot": {
    "2008": {
      "years": [
        2007,
        2022
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2022
        ],
        "1.6 THP": [
          2007,
          2019
        ]
      }
    },
    "208": {
      "years": [
        2013,
        2023
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2023
        ]
      }
    },
    "3008": {
      "years": [
        2004,
        2023
      ],
      "engines": {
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
      }
    },
    "301": {
      "years": [
        2004,
        2022
      ],
      "engines": {
        "1.2 PureTech": [
          2013,
          2022
        ],
        "1.6 HDi": [
          2004,
          2016
        ]
      }
    },
    "308": {
      "years": [
        2004,
        2023
      ],
      "engines": {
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
      }
    },
    "5008": {
      "years": [
        2009,
        2023
      ],
      "engines": {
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
      }
    },
    "508": {
      "years": [
        2007,
        2023
      ],
      "engines": {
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
    "Partner": {
      "years": [
        2004,
        2023
      ],
      "engines": {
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
    }
  },
  "Porsche": {
    "718": {
      "years": [
        2017,
        2023
      ],
      "engines": {}
    },
    "911": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Boxster": {
      "years": [
        2013,
        2017
      ],
      "engines": {}
    },
    "Cayenne": {
      "years": [
        2010,
        2024
      ],
      "engines": {
        "3.0": [
          2010,
          2020
        ]
      }
    },
    "Cayman": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "Macan": {
      "years": [
        2014,
        2024
      ],
      "engines": {
        "2.0": [
          2014,
          2021
        ]
      }
    },
    "Panamera": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "Taycan": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    }
  },
  "Renault": {
    "Captur": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Clio": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Duster": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    },
    "Kadjar": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Megane": {
      "years": [
        2005,
        2024
      ],
      "engines": {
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
      }
    },
    "Symbol": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    },
    "Taliant": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.5 dCi": [
          2005,
          2022
        ]
      }
    }
  },
  "Seat": {
    "Arona": {
      "years": [
        2012,
        2019
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ]
      }
    },
    "Ateca": {
      "years": [
        2012,
        2023
      ],
      "engines": {
        "1.5 TSI": [
          2017,
          2023
        ],
        "2.0 TDI": [
          2012,
          2022
        ]
      }
    },
    "Ibiza": {
      "years": [
        2008,
        2023
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2023
        ]
      }
    },
    "Leon": {
      "years": [
        2008,
        2023
      ],
      "engines": {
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
    }
  },
  "Skoda": {
    "Fabia": {
      "years": [
        2008,
        2020
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ],
        "1.0 TSI (EA211)": [
          2014,
          2018
        ]
      }
    },
    "Kamiq": {
      "years": [
        2012,
        2023
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ],
        "1.5 TSI": [
          2017,
          2023
        ]
      }
    },
    "Karoq": {
      "years": [
        2012,
        2023
      ],
      "engines": {
        "1.5 TSI": [
          2017,
          2023
        ],
        "2.0 TDI": [
          2012,
          2022
        ]
      }
    },
    "Octavia": {
      "years": [
        2008,
        2023
      ],
      "engines": {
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
      }
    },
    "Scala": {
      "years": [
        2012,
        2019
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ]
      }
    },
    "Superb": {
      "years": [
        2008,
        2022
      ],
      "engines": {
        "2.0 TDI": [
          2012,
          2022
        ]
      }
    }
  },
  "Suzuki": {
    "DL1000": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "DL650": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "GSX-R1000": {
      "years": [
        2017,
        2021
      ],
      "engines": {}
    },
    "Grand": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "Kizashi": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "S-Cross": {
      "years": [
        2005,
        2021
      ],
      "engines": {
        "1.3 DDiS": [
          2005,
          2021
        ]
      }
    },
    "SX4": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "Swift": {
      "years": [
        2017,
        2023
      ],
      "engines": {
        "1.0 Boosterjet": [
          2017,
          2023
        ]
      }
    },
    "V-Strom": {
      "years": [
        2020,
        2023
      ],
      "engines": {}
    },
    "Vitara": {
      "years": [
        2005,
        2022
      ],
      "engines": {
        "1.3 DDiS": [
          2005,
          2022
        ]
      }
    }
  },
  "Tesla": {
    "Cybertruck": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Model 3": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "Model S": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Model X": {
      "years": [
        2016,
        2024
      ],
      "engines": {}
    },
    "Model Y": {
      "years": [
        2020,
        2026
      ],
      "engines": {}
    }
  },
  "Tofaş": {
    "Doğan": {
      "years": [
        1990,
        2002
      ],
      "engines": {
        "1.6 i.e.": [
          1990,
          2002
        ]
      }
    },
    "Kartal": {
      "years": [
        1990,
        2002
      ],
      "engines": {
        "1.6 i.e.": [
          1990,
          2002
        ]
      }
    },
    "Şahin": {
      "years": [
        1990,
        2002
      ],
      "engines": {
        "1.6 i.e.": [
          1990,
          2002
        ]
      }
    }
  },
  "Toyota": {
    "4RUNNER": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "86": {
      "years": [
        2017,
        2020
      ],
      "engines": {}
    },
    "Avalon": {
      "years": [
        2012,
        2022
      ],
      "engines": {}
    },
    "BZ4X": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "C-HR": {
      "years": [
        2016,
        2023
      ],
      "engines": {
        "1.8 Hybrid": [
          2016,
          2023
        ]
      }
    },
    "Camry": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Corolla": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "1.5 (Dynamic Force)": [
          2019,
          2024
        ]
      }
    },
    "Corolla Cross": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Crown": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "FJ Cruiser": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "GR": {
      "years": [
        2023,
        2024
      ],
      "engines": {}
    },
    "GR86": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Grand Highlander": {
      "years": [
        2024,
        2024
      ],
      "engines": {}
    },
    "Highlander": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Hilux": {
      "years": [
        2015,
        2023
      ],
      "engines": {
        "2.4 D-4D": [
          2015,
          2023
        ]
      }
    },
    "Land Cruiser": {
      "years": [
        2013,
        2024
      ],
      "engines": {}
    },
    "Matrix": {
      "years": [
        2012,
        2012
      ],
      "engines": {}
    },
    "Mirai": {
      "years": [
        2016,
        2023
      ],
      "engines": {}
    },
    "Prius": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "RAV4": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Redundant": {
      "years": [
        2021,
        2022
      ],
      "engines": {}
    },
    "Sequoia": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Sienna": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Supra": {
      "years": [
        2020,
        2023
      ],
      "engines": {}
    },
    "Tacoma": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Tundra": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Venza": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "Yaris": {
      "years": [
        2012,
        2020
      ],
      "engines": {}
    }
  },
  "Volkswagen": {
    "Arteon": {
      "years": [
        2019,
        2023
      ],
      "engines": {}
    },
    "Atlas": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "Atlas Cross": {
      "years": [
        2020,
        2024
      ],
      "engines": {}
    },
    "Beetle": {
      "years": [
        2012,
        2019
      ],
      "engines": {}
    },
    "CC": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    },
    "Caddy": {
      "years": [
        2010,
        2022
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ],
        "2.0 TDI": [
          2010,
          2022
        ]
      }
    },
    "E-Golf": {
      "years": [
        2015,
        2019
      ],
      "engines": {}
    },
    "Eos": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "Golf": {
      "years": [
        2008,
        2024
      ],
      "engines": {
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
      }
    },
    "Gti": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "ID.4": {
      "years": [
        2021,
        2024
      ],
      "engines": {}
    },
    "Jetta": {
      "years": [
        2008,
        2024
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ]
      }
    },
    "Passat": {
      "years": [
        2011,
        2022
      ],
      "engines": {
        "2.0 TDI": [
          2011,
          2022
        ]
      }
    },
    "Polo": {
      "years": [
        2008,
        2020
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ],
        "DQ200 (7 ileri DSG)": [
          2010,
          2020
        ]
      }
    },
    "Routan": {
      "years": [
        2012,
        2014
      ],
      "engines": {}
    },
    "T-Roc": {
      "years": [
        2012,
        2023
      ],
      "engines": {
        "1.0 TSI": [
          2012,
          2019
        ],
        "1.5 TSI": [
          2017,
          2023
        ]
      }
    },
    "Taos": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "Tiguan": {
      "years": [
        2012,
        2024
      ],
      "engines": {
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
    "Touareg": {
      "years": [
        2012,
        2017
      ],
      "engines": {}
    }
  },
  "Volvo": {
    "C30": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "C40BEV": {
      "years": [
        2022,
        2024
      ],
      "engines": {}
    },
    "C70": {
      "years": [
        2012,
        2013
      ],
      "engines": {}
    },
    "S60": {
      "years": [
        2004,
        2024
      ],
      "engines": {
        "D2": [
          2004,
          2016
        ],
        "D3": [
          2010,
          2018
        ]
      }
    },
    "S80": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "S90": {
      "years": [
        2018,
        2024
      ],
      "engines": {}
    },
    "V60": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "V60CC": {
      "years": [
        2015,
        2024
      ],
      "engines": {}
    },
    "V90": {
      "years": [
        2018,
        2019
      ],
      "engines": {}
    },
    "V90CC": {
      "years": [
        2017,
        2024
      ],
      "engines": {}
    },
    "VN": {
      "years": [
        2013,
        2020
      ],
      "engines": {}
    },
    "VNL": {
      "years": [
        2012,
        2023
      ],
      "engines": {}
    },
    "XC40": {
      "years": [
        2019,
        2024
      ],
      "engines": {}
    },
    "XC60": {
      "years": [
        2012,
        2024
      ],
      "engines": {
        "D4": [
          2013,
          2021
        ]
      }
    },
    "XC70": {
      "years": [
        2012,
        2016
      ],
      "engines": {}
    },
    "XC90": {
      "years": [
        2012,
        2024
      ],
      "engines": {}
    },
    "XC90H": {
      "years": [
        2016,
        2021
      ],
      "engines": {}
    }
  }
} as CarTree;

export const TREE_BRANDS: string[] = Object.keys(CAR_TREE);

export function modelsOf(brand: string): string[] {
  return Object.keys(CAR_TREE[brand] ?? {});
}

/** Motor seçenekleri -- boş dizi dönebilir, bu normaldir. */
export function enginesOf(brand: string, model: string): string[] {
  return Object.keys(CAR_TREE[brand]?.[model]?.engines ?? {});
}

/**
 * Üretim yılları -- yeniden eskiye.
 *
 * Motor verilirse ve BİLİNİYORSA o motorun aralığı, aksi hâlde modelin
 * aralığı kullanılır. Motoru bilinmeyen bir seçim yıl listesini boşaltmamalı;
 * yoksa kullanıcı yıl bile seçemezdi.
 */
export function yearsOf(brand: string, model: string, engine?: string): number[] {
  const entry = CAR_TREE[brand]?.[model];
  if (!entry) return [];
  const range = (engine ? entry.engines[engine] : undefined) ?? entry.years;
  const [from, to] = range;
  return Array.from({ length: to - from + 1 }, (_, i) => to - i);
}
