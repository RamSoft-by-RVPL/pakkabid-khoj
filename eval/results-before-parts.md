# Evaluation

216 seller descriptions (24 products x 9 languages) searched against 37,057 distinct items from GeM tenders. A hit is a tender item matching the product's pattern in `queries.json`.

hit@k: share of searches with a right item in the top k. p@10: share of the top 10 that are right. mrr: mean of 1 / rank of the first right item (top 100).

## All languages

|  | hit@1 | hit@5 | hit@10 | p@10 | mrr |
|---|---|---|---|---|---|
| Param 2 Embedding | 0.81 | 0.94 | 0.95 | 0.79 | 0.87 |
| Keyword search (BM25) | 0.19 | 0.20 | 0.21 | 0.16 | 0.19 |
| PakkaBid word list | 0.08 | 0.09 | 0.09 | 0.08 | 0.08 |

## Param 2 Embedding by language

|  | hit@1 | hit@5 | hit@10 | p@10 | mrr |
|---|---|---|---|---|---|
| English | 0.88 | 0.96 | 0.96 | 0.89 | 0.92 |
| Hinglish (Latin script) | 0.83 | 0.92 | 0.96 | 0.81 | 0.88 |
| Hindi | 0.92 | 0.96 | 0.96 | 0.84 | 0.93 |
| Marathi | 0.75 | 0.96 | 0.96 | 0.78 | 0.83 |
| Gujarati | 0.75 | 0.92 | 0.96 | 0.83 | 0.83 |
| Bengali | 0.79 | 0.96 | 0.96 | 0.84 | 0.87 |
| Tamil | 0.79 | 0.88 | 0.92 | 0.66 | 0.84 |
| Telugu | 0.79 | 0.92 | 0.92 | 0.71 | 0.84 |
| Kannada | 0.79 | 1.00 | 1.00 | 0.78 | 0.88 |

## hit@5 by language and method

| | Param 2 Embedding | Keyword search (BM25) | PakkaBid word list |
|---|---|---|---|
| English | 0.96 | 0.83 | 0.79 |
| Hinglish (Latin script) | 0.92 | 0.96 | 0.00 |
| Hindi | 0.96 | 0.00 | 0.00 |
| Marathi | 0.96 | 0.00 | 0.00 |
| Gujarati | 0.92 | 0.00 | 0.00 |
| Bengali | 0.96 | 0.00 | 0.00 |
| Tamil | 0.88 | 0.00 | 0.00 |
| Telugu | 0.92 | 0.00 | 0.00 |
| Kannada | 1.00 | 0.00 | 0.00 |

## Param misses (no right item in the top 5)

| product | language | search | Param's first item |
|---|---|---|---|
| laptop | Tamil | நாங்கள் மடிக்கணினிகளை வழங்குகிறோம் | Computers |
| chair | Hinglish (Latin script) | hum office ki kursiyan banate hain | office cair |
| almirah | Gujarati | અમે સ્ટીલના કબાટ બનાવીએ છીએ | Steel box |
| security | English | We provide security guards | Camera Guard |
| security | Hinglish (Latin script) | hum security guard provide karte hain | Camera Guard |
| security | Hindi | हम सुरक्षा गार्ड उपलब्ध कराते हैं | Camera Guard |
| security | Marathi | आम्ही सुरक्षा रक्षक पुरवतो | Protective Shutter |
| security | Gujarati | અમે સિક્યુરિટી ગાર્ડ પૂરા પાડીએ છીએ | Chest Guard |
| security | Bengali | আমরা নিরাপত্তারক্ষী সরবরাহ করি | Safety Mat |
| security | Tamil | நாங்கள் பாதுகாப்பு காவலர்களை வழங்குகிறோம் | Protection Panels |
| security | Telugu | మేము సెక్యూరిటీ గార్డులను అందిస్తాము | Camera Guard |
| air_conditioner | Tamil | நாங்கள் குளிர்சாதனங்களை விற்று பொருத்துகிறோம் | Refrigerator Cold Storage |
| air_conditioner | Telugu | మేము ఏసీలు అమ్మి అమర్చుతాము | ASSY RELEASE CABLE COMP |

## Gold items per product

| product | right items in the index |
|---|---|
| desktop | 436 |
| laptop | 361 |
| printer | 460 |
| toner | 541 |
| ups | 501 |
| cctv | 355 |
| chair | 776 |
| almirah | 252 |
| led_light | 573 |
| gym | 283 |
| hospital_bed | 278 |
| stationery | 1582 |
| uniform | 455 |
| medical | 256 |
| paper | 167 |
| solar | 90 |
| sports | 227 |
| cleaning | 342 |
| fan | 165 |
| table | 1741 |
| security | 212 |
| vehicle_hire | 72 |
| air_conditioner | 182 |
| water_purifier | 78 |
