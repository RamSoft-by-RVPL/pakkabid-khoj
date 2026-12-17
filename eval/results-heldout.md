# Test set 3: two products in one sentence (50 sentences)

Written after the split rule was chosen; not used to tune it. Found at k: the top k items hold both products.

| Method | both in top 2 | both in top 5 | both in top 10 |
|---|---|---|---|
| Param, whole sentence | 0.32 | 0.56 | 0.70 |
| Param, split at "and" (the product) | 0.32 | 0.74 | 0.76 |
| BM25 | 0.12 | 0.22 | 0.28 |

Both in top 5, by language:

| Language | Param | Split | BM25 |
|---|---|---|---|
| English | 0.70 | 0.80 | 0.70 |
| Hinglish | 0.50 | 0.70 | 0.40 |
| Hindi | 0.50 | 0.80 | 0.00 |
| Tamil | 0.50 | 0.60 | 0.00 |
| Bengali | 0.60 | 0.80 | 0.00 |

Split misses at 5 (13):

- Hum LED light aur ceiling fan supply karte hain
- हम एलईडी लाइट और सीलिंग पंखे सप्लाई करते हैं
- நாங்கள் எல்இடி விளக்குகள் மற்றும் சீலிங் மின்விசிறிகள் வழங்குகிறோம்
- We manufacture bandages and disposable syringes
- Hum bandage aur disposable syringe banate hain
- हम पट्टियाँ और डिस्पोज़ेबल सिरिंज बनाते हैं
- நாங்கள் கட்டுத்துணிகள் மற்றும் ஒருமுறை பயன்படுத்தும் சிரிஞ்ச்கள் தயாரிக்கிறோம்
- আমরা ব্যান্ডেজ এবং ডিসপোজেবল সিরিঞ্জ তৈরি করি
- நாங்கள் கை சுத்திகரிப்பான் மற்றும் பினாயில் தயாரிக்கிறோம்
- Hum tirpal aur tent supply karte hain
- நாங்கள் தார்ப்பாய்கள் மற்றும் கூடாரங்கள் வழங்குகிறோம்
- আমরা ত্রিপল এবং তাঁবু সরবরাহ করি
- We make footballs and cricket bats
