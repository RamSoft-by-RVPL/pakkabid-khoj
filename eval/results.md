# Evaluation

216 seller descriptions (24 products x 9 languages) searched against 41,895 distinct items from GeM tenders. A hit is a tender item matching the product's pattern in `queries.json`.

hit@k: share of searches with a right item in the top k. p@10: share of the top 10 that are right. mrr: mean of 1 / rank of the first right item (top 100).

## All languages

|  | hit@1 | hit@5 | hit@10 | p@10 | mrr |
|---|---|---|---|---|---|
| Param 2 Embedding | 0.81 | 0.97 | 0.98 | 0.80 | 0.88 |
| Param, split at "and" (the product) | 0.81 | 0.97 | 0.98 | 0.80 | 0.88 |
| Keyword search (BM25) | 0.19 | 0.21 | 0.22 | 0.17 | 0.20 |
| PakkaBid word list | 0.07 | 0.09 | 0.09 | 0.08 | 0.08 |

## Param 2 Embedding by language

|  | hit@1 | hit@5 | hit@10 | p@10 | mrr |
|---|---|---|---|---|---|
| English | 0.96 | 1.00 | 1.00 | 0.89 | 0.98 |
| Hinglish (Latin script) | 0.83 | 0.96 | 0.96 | 0.83 | 0.90 |
| Hindi | 0.96 | 1.00 | 1.00 | 0.85 | 0.97 |
| Marathi | 0.71 | 0.96 | 1.00 | 0.78 | 0.82 |
| Gujarati | 0.75 | 0.96 | 1.00 | 0.83 | 0.84 |
| Bengali | 0.79 | 0.96 | 0.96 | 0.82 | 0.87 |
| Tamil | 0.79 | 0.92 | 0.92 | 0.67 | 0.84 |
| Telugu | 0.79 | 0.96 | 0.96 | 0.75 | 0.85 |
| Kannada | 0.75 | 1.00 | 1.00 | 0.80 | 0.86 |

## hit@5 by language and method

| | Param 2 Embedding | Param, split at "and" (the product) | Keyword search (BM25) | PakkaBid word list |
|---|---|---|---|---|
| English | 1.00 | 1.00 | 0.92 | 0.79 |
| Hinglish (Latin script) | 0.96 | 0.96 | 1.00 | 0.00 |
| Hindi | 1.00 | 1.00 | 0.00 | 0.00 |
| Marathi | 0.96 | 0.96 | 0.00 | 0.00 |
| Gujarati | 0.96 | 0.96 | 0.00 | 0.00 |
| Bengali | 0.96 | 0.96 | 0.00 | 0.00 |
| Tamil | 0.92 | 0.92 | 0.00 | 0.00 |
| Telugu | 0.96 | 0.96 | 0.00 | 0.00 |
| Kannada | 1.00 | 1.00 | 0.00 | 0.00 |

Sanity check: scored against the next product's pattern, Param's hit@5 is 0.05 (a few neighbours are related, such as desktop and laptop).

## Param misses (no right item in the top 5)

| product | language | search | Param's first item |
|---|---|---|---|
| laptop | Tamil | நாங்கள் மடிக்கணினிகளை வழங்குகிறோம் | Computers |
| chair | Hinglish (Latin script) | hum office ki kursiyan banate hain | office cair |
| almirah | Marathi | आम्ही स्टीलची कपाटे बनवतो | Steel wool |
| almirah | Gujarati | અમે સ્ટીલના કબાટ બનાવીએ છીએ | Steel box |
| security | Bengali | আমরা নিরাপত্তারক্ষী সরবরাহ করি | Safety Mat |
| air_conditioner | Tamil | நாங்கள் குளிர்சாதனங்களை விற்று பொருத்துகிறோம் | Refrigerator Cold Storage |
| air_conditioner | Telugu | మేము ఏసీలు అమ్మి అమర్చుతాము | Asus |

## Gold items per product

| product | right items in the index |
|---|---|
| desktop | 480 |
| laptop | 383 |
| printer | 556 |
| toner | 617 |
| ups | 561 |
| cctv | 377 |
| chair | 817 |
| almirah | 262 |
| led_light | 664 |
| gym | 301 |
| hospital_bed | 287 |
| stationery | 1698 |
| uniform | 512 |
| medical | 308 |
| paper | 184 |
| solar | 108 |
| sports | 233 |
| cleaning | 387 |
| fan | 177 |
| table | 1918 |
| security | 225 |
| vehicle_hire | 105 |
| air_conditioner | 213 |
| water_purifier | 82 |
