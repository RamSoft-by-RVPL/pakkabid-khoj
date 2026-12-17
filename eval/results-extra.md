# Second test set: 25 products x 12 languages

300 seller sentences from `demo/seed_queries.json`, gold patterns beside them. Written by us, not checked by native speakers.

| | hit@1 | hit@5 | p@10 |
|---|---|---|---|
| Param 2 Embedding | 0.84 | 0.94 | 0.60 |
| Param, split at "and" (the product) | 0.84 | 0.95 | 0.60 |
| Keyword search (BM25) | 0.13 | 0.15 | 0.09 |

## hit@5 by language

| | Param | Param, split | BM25 |
|---|---|---|---|
| English | 1.00 | 1.00 | 0.88 |
| Hinglish | 0.84 | 0.88 | 0.92 |
| Hindi | 0.92 | 0.96 | 0.00 |
| Marathi | 0.92 | 0.92 | 0.00 |
| Gujarati | 0.92 | 0.92 | 0.00 |
| Bengali | 0.96 | 1.00 | 0.00 |
| Tamil | 0.96 | 0.96 | 0.00 |
| Telugu | 1.00 | 1.00 | 0.00 |
| Kannada | 1.00 | 1.00 | 0.00 |
| Malayalam | 0.96 | 0.96 | 0.00 |
| Punjabi | 0.96 | 0.96 | 0.00 |
| Odia | 0.84 | 0.88 | 0.00 |

Sanity check: scored against the next product's pattern, Param's hit@5 is 0.01.

## Misses of the product's ranking (no right item in the top 5)

| product | language | search | Param's first item |
|---|---|---|---|
| bedsheet | Hinglish | hum cotton ki chadar aur kambal banate hain | Cotton Cloth |
| bedsheet | Hindi | हम सूती चादरें और कंबल बनाते हैं | Cotton Cloth |
| bedsheet | Gujarati | અમે કપાસની ચાદર અને ધાબળા બનાવીએ છીએ | Cotton Cloth |
| bedsheet | Punjabi | ਅਸੀਂ ਸੂਤੀ ਚਾਦਰਾਂ ਅਤੇ ਕੰਬਲ ਬਣਾਉਂਦੇ ਹਾਂ | Cotton Threads |
| bedsheet | Odia | ଆମେ ସୂତା ଚାଦର ଓ କମ୍ବଳ ତିଆରି କରୁ | Cotton Cloth |
| water_tank | Hinglish | hum plastic ki paani ki tanki banate hain | Bucket Plastic |
| water_tank | Marathi | आम्ही प्लास्टिकच्या पाण्याच्या टाक्या बनवतो | Potable Water Bottles |
| fire_extinguisher | Odia | ଆମେ ଅଗ୍ନିଶମ ଯନ୍ତ୍ର ଯୋଗାଉ ଓ ରିଫିଲ କରୁ | Supply of Fire Alarm |
| agri | Marathi | आम्ही शेतीची अवजारे आणि फवारणी पंप बनवतो | Agarbatti Making Padal Machine |
| mattress | Hinglish | hum foam ke gadde aur takiye banate hain | Wet And Dry Broom Bamboo |
| mattress | Gujarati | અમે ફોમના ગાદલા અને ઓશીકાં બનાવીએ છીએ | Foam cushion |
| mattress | Tamil | நாங்கள் நுரை மெத்தைகளும் தலையணைகளும் தயாரிக்கிறோம் | Fabric |
| mattress | Malayalam | ഞങ്ങൾ ഫോം മെത്തകളും തലയിണകളും നിർമ്മിക്കുന്നു | Making of threads with helixcoil |
| mattress | Odia | ଆମେ ଫୋମ ଗଦି ଓ ତକିଆ ତିଆରି କରୁ | Foam tape |
