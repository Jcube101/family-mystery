"""Every fixed line the host says, in each language.

The first three languages have every line. The rest have only what a game needs, so `line` falls back to English.
"""

# Fixed lines, so that permission is asked the same way every time.
# All but the English is AI-written, and not yet checked by fluent speakers.
LINES = {
    "en-IN": {
        "safe": "I don't know how it ends. Only {storyteller} does.",
        "hello": "Hello! I'm an AI radio host, and I keep a written record of this call.",
        "code_ask": "If you have a mystery to solve, tell me its four-digit code, or press the keys.",
        "code_example": "If you don't have one, try one, two, one, zero.",
        "code_more": "Go on.",
        "code_found": "Got it. One moment.",
        "code_unknown": "I can't find a mystery with that code. Try it once more.",
        "code_again": "Sorry, I didn't catch four digits. Say them slowly, or press the keys.",
        "code_bye": "I still can't find it. Please check the code with your family, and ring me again. Goodbye!",
        "story": "Hello! I'm an AI radio host, not a person. I'd love to hear a true story from your "
        "life, and turn it into a mystery for your family to play. To do that, I need to record "
        "your words in writing. Is that all right with you?",
        "story_again": "Sorry, I want to be sure. May I save your words in writing? Please say yes or no.",
        "story_no": "That's completely all right. I haven't saved anything. Goodbye, and take care.",
        "approve": "Hello! I'm the AI radio host you told your story to. This call is recorded in "
        "writing. Here is the mystery I made from your story.",
        "approve_ask": "I have kept your secret part out of it. May your family play this mystery now?",
        "approve_again": "Sorry, I want to be sure. May your family play it? Please say yes or no.",
        "approve_yes": "Thank you. It's open for your family now. When they ask how it ends, only you can tell them. Goodbye!",
        "approve_no": "That's fine. I'll keep it closed, and nobody can play it. Goodbye, and take care.",
        "tip": "A tip from your host. Try asking {name}: {ask}",
        "won": "That's it, you've found every clue! So, what do you think really happened?",
        "ring_them": "Only {storyteller} knows if you're right, so ring {storyteller} now and ask what "
        "really happened. Thank you for playing. Goodbye!",
        "put_through": "Only {storyteller} knows what really happened. This story is made up, so an AI voice "
        "is playing {storyteller}. I'm putting you through now.",
        "finish": "And that's the whole story. Now ring someone in your own family, and ask for one of theirs. Goodbye!",
        "gone_quiet": "You've gone quiet, so I'll close the case for now. You found {found} of the {total} clues. Next time, "
        "have another word with {name}. Goodbye!",
        "time_up": "I'm sorry, we're out of time. You found {found} of the {total} clues. Next time, have another word "
        "with {name}. Goodbye!",
        "ring_ask": "Thank you. It's open for your family now. One more thing. When someone finds every clue, may I ring you on "
        "this number and put them through, so that you can tell them the ending yourself?",
        "ring_again": "Sorry, I want to be sure. May I ring you when they've solved it? Please say yes or no.",
        "ring_yes": "Lovely, I'll ring you then. I won't listen in, and I won't record what you two say. Goodbye!",
        "home_offer": "Only {storyteller} knows if you're right. Shall I ring {storyteller} for you now? "
        "Say yes if it's a good time for them.",
        "home_ringing": "Ringing {storyteller} now. I'll leave you two alone, and I won't listen in or record you. Goodbye!",
        "home_hello": "Hello! I'm the AI radio host you told your story to. Someone in your family has found every clue in your "
        "mystery, and they are on the line to hear the ending from you. I won't listen in or record you. To talk to them, press any number.",
        "home_missed": "Nobody picked up. Try them yourself a little later, and ask what really happened. Goodbye!",
    },
    "ta-IN": {
        "safe": "முடிவு என்னன்னு எனக்குத் தெரியாது. {storyteller}-க்கு மட்டும்தான் தெரியும்.",
        "hello": "வணக்கம்! நான் ஒரு AI radio host. இந்த call எழுத்துல பதிவாகுது.",
        "code_more": "சொல்லுங்க.",
        "code_found": "கிடைச்சிருச்சு. ஒரு நிமிஷம்.",
        "code_unknown": "அந்த code-ல எந்தக் கதையும் இல்ல. இன்னொரு தடவை சொல்லுங்க.",
        "code_again": "மன்னிக்கணும், நாலு எண்ணும் சரியா கேக்கல. மெதுவா சொல்லுங்க, இல்ல phone-ல அழுத்துங்க.",
        "code_bye": "இன்னும் கிடைக்கல. உங்க குடும்பத்துகிட்ட code-ஐ சரிபார்த்துட்டு மறுபடி கூப்பிடுங்க. வணக்கம்!",
        "story": "வணக்கம்! நான் ஒரு AI radio host, மனிதர் இல்ல. உங்க வாழ்க்கையில நடந்த ஒரு உண்மைக் கதையைக் "
        "கேட்க ஆசையா இருக்கு. அதை உங்க குடும்பம் விளையாடற ஒரு மர்மக் கதையா மாத்துவேன். அதுக்கு நீங்க "
        "சொல்றதை எழுத்துல பதிவு பண்ணணும். உங்களுக்குச் சம்மதமா?",
        "story_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். நீங்க சொல்றதை எழுத்துல பதிவு பண்ணலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "story_no": "பரவாயில்லைங்க. நான் எதையும் பதிவு பண்ணல. வணக்கம், உடம்பைப் பாத்துக்கோங்க.",
        "approve": "வணக்கம்! நீங்க கதை சொன்னீங்களே, அந்த AI radio host நான். இந்த call எழுத்துல பதிவாகுது. "
        "உங்க கதையிலிருந்து நான் உருவாக்கின மர்மக் கதை இதுதான்.",
        "approve_ask": "உங்க ரகசியப் பகுதியை நான் இதுல சேர்க்கல. இதை இப்போ உங்க குடும்பம் விளையாடலாமா?",
        "approve_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். உங்க குடும்பம் இதை விளையாடலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "approve_yes": "ரொம்ப நன்றி. இனிமே உங்க குடும்பம் இதை விளையாடலாம். முடிவு என்னன்னு கேட்டா, நீங்க மட்டும்தான் சொல்ல முடியும். வணக்கம்!",
        "approve_no": "சரிங்க. இதை மூடியே வைக்கிறேன், யாரும் விளையாட முடியாது. வணக்கம், உடம்பைப் பாத்துக்கோங்க.",
        "tip": "உங்க host-கிட்ட இருந்து ஒரு tip. {name} கிட்ட இதைக் கேட்டுப் பாருங்க: {ask}",
        "won": "அவ்வளவுதான், எல்லா clue-வும் கண்டுபிடிச்சிட்டீங்க! "
        "சரி, உண்மையில என்ன நடந்திருக்கும்னு நீங்க நினைக்கிறீங்க?",
        "ring_them": "உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இப்பவே {storyteller}-ஐ "
        "கூப்பிட்டு, என்ன நடந்துச்சுன்னு கேளுங்க. விளையாடினதுக்கு நன்றி. வணக்கம்!",
        "put_through": "உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இது கற்பனைக் கதை, "
        "அதனால {storyteller}-ஆ பேசப் போறது ஒரு AI குரல். இதோ, இப்போ இணைக்கிறேன்.",
        "finish": "இதுதான் முழுக் கதை. இப்போ உங்க குடும்பத்துல ஒருத்தரைக் கூப்பிட்டு, அவங்க கதையைக் கேளுங்க. வணக்கம்!",
        "gone_quiet": "உங்க குரல் கேக்கல, அதனால இப்போதைக்கு இதோட முடிச்சுக்கலாம். {total} clue-ல {found} கண்டுபிடிச்சிருக்கீங்க. "
        "அடுத்த தடவை {name} கிட்ட இன்னும் கொஞ்சம் பேசிப் பாருங்க. வணக்கம்!",
        "time_up": "மன்னிக்கணும், நேரம் முடிஞ்சிருச்சு. {total} clue-ல {found} கண்டுபிடிச்சிருக்கீங்க. அடுத்த தடவை "
        "{name} கிட்ட இன்னும் கொஞ்சம் பேசிப் பாருங்க. வணக்கம்!",
        "ring_ask": "ரொம்ப நன்றி. இனிமே உங்க குடும்பம் இதை விளையாடலாம். இன்னொரு விஷயம். யாராவது எல்லா clue-வும் "
        "கண்டுபிடிச்சா, இந்த number-ல உங்களைக் கூப்பிட்டு அவங்களோட இணைக்கலாமா? முடிவை நீங்களே சொல்லலாம்.",
        "ring_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். அவங்க கண்டுபிடிச்சதும் உங்களைக் கூப்பிடலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "ring_yes": "சரிங்க, அப்போ கூப்பிடறேன். நீங்க ரெண்டு பேரும் பேசறதை நான் கேக்க மாட்டேன், பதிவும் பண்ண மாட்டேன். வணக்கம்!",
        "home_offer": "உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இப்போ {storyteller}-ஐ "
        "உங்களுக்காகக் கூப்பிடவா? அவங்களுக்கு இது நல்ல நேரம்னா, ஆமான்னு சொல்லுங்க.",
        "home_ringing": "இதோ, {storyteller}-ஐ கூப்பிடறேன். நீங்க ரெண்டு பேரும் பேசுங்க. நான் கேக்க மாட்டேன், பதிவும் பண்ண மாட்டேன். வணக்கம்!",
        "home_hello": "வணக்கம்! நீங்க கதை சொன்னீங்களே, அந்த AI radio host நான். உங்க குடும்பத்துல ஒருத்தர் உங்க கதையோட எல்லா "
        "clue-வும் கண்டுபிடிச்சிட்டாங்க. முடிவை உங்ககிட்ட கேக்க line-ல காத்துட்டு இருக்காங்க. நீங்க பேசறதை நான் கேக்க மாட்டேன், "
        "பதிவும் பண்ண மாட்டேன். அவங்களோட பேச, phone-ல ஏதாவது ஒரு எண்ணை அழுத்துங்க.",
        "home_missed": "யாரும் எடுக்கல. கொஞ்ச நேரம் கழிச்சு நீங்களே கூப்பிட்டு, உண்மையில என்ன நடந்துச்சுன்னு கேளுங்க. வணக்கம்!",
    },
    "hi-IN": {
        "safe": "अंत क्या हुआ, मुझे नहीं पता। यह सिर्फ़ {storyteller} को पता है।",
        "hello": "नमस्ते! मैं एक AI radio host हूँ। यह call लिखकर रखी जा रही है।",
        "code_more": "आगे बोलिए।",
        "code_found": "मिल गया। एक पल रुकिए।",
        "code_unknown": "इस code की कोई कहानी नहीं मिली। एक बार फिर बताइए।",
        "code_again": "माफ़ कीजिए, चारों अंक समझ नहीं आए। धीरे से बोलिए, या phone पर दबाइए।",
        "code_bye": "अब भी नहीं मिला। अपने परिवार से code पूछकर फिर call कीजिए। नमस्ते!",
        "story": "नमस्ते! मैं एक AI radio host हूँ, इंसान नहीं। मैं आपकी ज़िंदगी की एक सच्ची कहानी सुनना चाहती हूँ, "
        "और उसे आपके परिवार के खेलने के लिए एक रहस्य बनाऊँगी। इसके लिए मुझे आपकी बातें लिखकर रखनी होंगी। क्या यह ठीक है?",
        "story_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। क्या मैं आपकी बातें लिखकर रख सकती हूँ? हाँ या नहीं कहिए।",
        "story_no": "कोई बात नहीं। मैंने कुछ भी नहीं रखा है। नमस्ते, अपना ख़याल रखिए।",
        "approve": "नमस्ते! मैं वही AI radio host हूँ जिसे आपने अपनी कहानी सुनाई थी। यह call लिखकर रखी जा रही है। "
        "आपकी कहानी से मैंने यह रहस्य बनाया है।",
        "approve_ask": "आपकी राज़ वाली बात मैंने इसमें नहीं रखी है। क्या आपका परिवार अब इसे खेल सकता है?",
        "approve_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। क्या आपका परिवार इसे खेल सकता है? हाँ या नहीं कहिए।",
        "approve_yes": "बहुत धन्यवाद। अब आपका परिवार इसे खेल सकता है। अंत क्या हुआ, यह सिर्फ़ आप बता सकते हैं। नमस्ते!",
        "approve_no": "ठीक है। मैं इसे बंद रखूँगी, कोई इसे नहीं खेल पाएगा। नमस्ते, अपना ख़याल रखिए।",
        "tip": "आपके host की तरफ़ से एक tip. {name} से यह पूछकर देखिए: {ask}",
        "won": "बस, आपने सारे clue ढूँढ लिए! तो, आपको क्या लगता है, असल में क्या हुआ था?",
        "ring_them": "सच सिर्फ़ {storyteller} को पता है, तो अभी {storyteller} को call कीजिए और पूछिए कि "
        "असल में क्या हुआ था। खेलने के लिए धन्यवाद। नमस्ते!",
        "put_through": "सच सिर्फ़ {storyteller} को पता है। यह कहानी काल्पनिक है, इसलिए {storyteller} की "
        "आवाज़ एक AI की है। मैं अभी आपकी बात करवाती हूँ।",
        "finish": "यही थी पूरी कहानी। अब अपने परिवार में किसी को call कीजिए, और उनकी कहानी सुनिए। नमस्ते!",
        "gone_quiet": "आपकी आवाज़ नहीं आ रही, तो अभी के लिए यहीं रुकते हैं। आपने {total} में से {found} clue ढूँढे। अगली बार {name} से "
        "थोड़ी और बात कीजिए। नमस्ते!",
        "time_up": "माफ़ कीजिए, समय ख़त्म हो गया। आपने {total} में से {found} clue ढूँढे। अगली बार {name} से थोड़ी और बात "
        "कीजिए। नमस्ते!",
        "ring_ask": "बहुत धन्यवाद। अब आपका परिवार इसे खेल सकता है। एक बात और। जब कोई सारे clue ढूँढ ले, तो क्या मैं आपको इसी "
        "number पर call करके उनसे मिलवा सकती हूँ, ताकि अंत आप ख़ुद सुनाएँ?",
        "ring_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। जब वे इसे सुलझा लें, तो क्या मैं आपको call करूँ? हाँ या नहीं कहिए।",
        "ring_yes": "बहुत अच्छा, तब मैं call करूँगी। आप दोनों की बातें मैं न सुनूँगी, न लिखकर रखूँगी। नमस्ते!",
        "home_offer": "सच सिर्फ़ {storyteller} को पता है। क्या मैं अभी {storyteller} को call करूँ? अगर उनके लिए "
        "यह सही समय है, तो हाँ कहिए।",
        "home_ringing": "मैं {storyteller} को call कर रही हूँ। अब आप दोनों बात कीजिए। मैं न सुनूँगी, न कुछ लिखकर रखूँगी। नमस्ते!",
        "home_hello": "नमस्ते! मैं वही AI radio host हूँ जिसे आपने अपनी कहानी सुनाई थी। आपके परिवार में किसी ने आपकी कहानी के सारे clue "
        "ढूँढ लिए हैं, और वे अंत आपसे सुनने के लिए line पर हैं। मैं आपकी बातें न सुनूँगी, न लिखकर रखूँगी। उनसे बात करने के लिए phone पर "
        "कोई भी नंबर दबाइए।",
        "home_missed": "किसी ने phone नहीं उठाया। थोड़ी देर बाद ख़ुद call कीजिए, और पूछिए कि असल में क्या हुआ था। नमस्ते!",
    },
    "bn-IN": {
        "safe": "শেষে কী হয়েছিল, আমি জানি না। সেটা শুধু {storyteller} জানেন।",
        "hello": "নমস্কার! আমি একজন AI রেডিও হোস্ট। এই কলের কথা লিখে রাখা হচ্ছে।",
        "tip": "আপনার হোস্টের তরফ থেকে একটা টিপ। {name}: এঁকে জিজ্ঞেস করে দেখুন, {ask}",
        "won": "ব্যস, আপনি সব সূত্র খুঁজে পেয়েছেন! তাহলে, আপনার কী মনে হয়, আসলে কী হয়েছিল?",
        "ring_them": "আসলে কী হয়েছিল, শুধু {storyteller} জানেন। এখনই ফোন করে জিজ্ঞেস করুন। খেলার জন্য ধন্যবাদ। নমস্কার!",
        "put_through": "আসলে কী হয়েছিল, শুধু {storyteller} জানেন। গল্পটা বানানো, তাই {storyteller}-র গলাটাও AI-এর। এখনই কথা বলিয়ে দিচ্ছি।",
        "finish": "এই ছিল পুরো গল্প। এবার নিজের পরিবারের কাউকে ফোন করুন, আর তাঁর একটা গল্প শুনুন। নমস্কার!",
        "gone_quiet": "আপনার গলা শোনা যাচ্ছে না, তাই আজ এখানেই থামি। আপনি {total}টার মধ্যে {found}টা সূত্র পেয়েছেন। পরের বার {name}-এর সঙ্গে আরেকটু কথা বলবেন। নমস্কার!",
        "time_up": "দুঃখিত, সময় শেষ। আপনি {total}টার মধ্যে {found}টা সূত্র পেয়েছেন। পরের বার {name}-এর সঙ্গে আরেকটু কথা বলবেন। নমস্কার!",
        "home_offer": "আসলে কী হয়েছিল, শুধু {storyteller} জানেন। আমি কি এখন {storyteller}-কে ফোন করব? ওঁর জন্য সময়টা ঠিক হলে হ্যাঁ বলুন।",
        "home_ringing": "আমি {storyteller}-কে ফোন করছি। এবার আপনারা দুজনে কথা বলুন। আমি শুনব না, কিছু লিখেও রাখব না। নমস্কার!",
    },
    "te-IN": {
        "safe": "చివరికి ఏం జరిగిందో నాకు తెలియదు. అది {storyteller}కి మాత్రమే తెలుసు.",
        "hello": "నమస్కారం! నేను ఒక AI రేడియో హోస్ట్‌ని. ఈ కాల్‌ని రాసి ఉంచుతున్నాం.",
        "tip": "మీ హోస్ట్ నుంచి ఒక టిప్. {name}ని ఇది అడిగి చూడండి: {ask}",
        "won": "అంతే, మీరు క్లూలన్నీ కనిపెట్టేశారు! మరి, అసలు ఏం జరిగిందని మీరు అనుకుంటున్నారు?",
        "ring_them": "అసలు ఏం జరిగిందో {storyteller}కి మాత్రమే తెలుసు. ఇప్పుడే ఫోన్ చేసి అడగండి. ఆడినందుకు థాంక్స్. నమస్కారం!",
        "put_through": "అసలు ఏం జరిగిందో {storyteller}కి మాత్రమే తెలుసు. ఇది కల్పిత కథ, అందుకే {storyteller}గా మాట్లాడేది ఒక AI గొంతు. ఇప్పుడే కలుపుతున్నాను.",
        "finish": "ఇదీ మొత్తం కథ. ఇప్పుడు మీ ఇంట్లో ఒకరికి ఫోన్ చేసి, వాళ్ల కథ అడగండి. నమస్కారం!",
        "gone_quiet": "మీ గొంతు వినిపించడం లేదు, అందుకే ఇప్పటికి ఇక్కడ ఆపేద్దాం. మీరు {total} క్లూలలో {found} కనిపెట్టారు. ఈసారి {name}తో ఇంకొంచెం మాట్లాడండి. నమస్కారం!",
        "time_up": "క్షమించండి, టైమ్ అయిపోయింది. మీరు {total} క్లూలలో {found} కనిపెట్టారు. ఈసారి {name}తో ఇంకొంచెం మాట్లాడండి. నమస్కారం!",
        "home_offer": "అసలు ఏం జరిగిందో {storyteller}కి మాత్రమే తెలుసు. ఇప్పుడు {storyteller}కి ఫోన్ చేయమంటారా? వాళ్లకి ఇది మంచి సమయమైతే అవునని చెప్పండి.",
        "home_ringing": "{storyteller}కి ఫోన్ చేస్తున్నాను. ఇక మీరిద్దరూ మాట్లాడుకోండి. నేను వినను, ఏదీ రాసి ఉంచను. నమస్కారం!",
    },
    "kn-IN": {
        "safe": "ಕೊನೆಗೆ ಏನಾಯ್ತು ಅಂತ ನನಗೆ ಗೊತ್ತಿಲ್ಲ. ಅದು {storyteller}ಗೆ ಮಾತ್ರ ಗೊತ್ತು.",
        "hello": "ನಮಸ್ಕಾರ! ನಾನು ಒಬ್ಬ AI ರೇಡಿಯೋ ಹೋಸ್ಟ್. ಈ ಕರೆಯನ್ನ ಬರೆದು ಇಡಲಾಗ್ತಿದೆ.",
        "tip": "ನಿಮ್ಮ ಹೋಸ್ಟ್ ಕಡೆಯಿಂದ ಒಂದು ಟಿಪ್. {name} ಹತ್ರ ಇದನ್ನ ಕೇಳಿ ನೋಡಿ: {ask}",
        "won": "ಅಷ್ಟೇ, ಎಲ್ಲಾ ಸುಳಿವುಗಳನ್ನೂ ಕಂಡುಹಿಡಿದಿದ್ದೀರಿ! ಹಾಗಾದ್ರೆ, ನಿಜವಾಗ್ಲೂ ಏನಾಯ್ತು ಅಂತ ನಿಮಗನ್ಸುತ್ತೆ?",
        "ring_them": "ನಿಜವಾಗ್ಲೂ ಏನಾಯ್ತು ಅಂತ {storyteller}ಗೆ ಮಾತ್ರ ಗೊತ್ತು. ಈಗಲೇ ಫೋನ್ ಮಾಡಿ ಕೇಳಿ. ಆಡಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದ. ನಮಸ್ಕಾರ!",
        "put_through": "ನಿಜವಾಗ್ಲೂ ಏನಾಯ್ತು ಅಂತ {storyteller}ಗೆ ಮಾತ್ರ ಗೊತ್ತು. ಇದು ಕಾಲ್ಪನಿಕ ಕಥೆ, ಹಾಗಾಗಿ {storyteller} ಆಗಿ ಮಾತಾಡೋದು ಒಂದು AI ಧ್ವನಿ. ಈಗಲೇ ಸಂಪರ್ಕ ಮಾಡಿಸ್ತೀನಿ.",
        "finish": "ಇದೇ ಪೂರ್ತಿ ಕಥೆ. ಈಗ ನಿಮ್ಮ ಮನೆಯವರಲ್ಲಿ ಒಬ್ಬರಿಗೆ ಫೋನ್ ಮಾಡಿ, ಅವರ ಕಥೆ ಕೇಳಿ. ನಮಸ್ಕಾರ!",
        "gone_quiet": "ನಿಮ್ಮ ಧ್ವನಿ ಕೇಳಿಸ್ತಿಲ್ಲ, ಹಾಗಾಗಿ ಸದ್ಯಕ್ಕೆ ಇಲ್ಲಿಗೇ ನಿಲ್ಲಿಸೋಣ. ನೀವು {total} ಸುಳಿವುಗಳಲ್ಲಿ {found} ಕಂಡುಹಿಡಿದ್ರಿ. ಮುಂದಿನ ಸಲ {name} ಜೊತೆ ಇನ್ನೂ ಸ್ವಲ್ಪ ಮಾತಾಡಿ. ನಮಸ್ಕಾರ!",
        "time_up": "ಕ್ಷಮಿಸಿ, ಸಮಯ ಮುಗೀತು. ನೀವು {total} ಸುಳಿವುಗಳಲ್ಲಿ {found} ಕಂಡುಹಿಡಿದ್ರಿ. ಮುಂದಿನ ಸಲ {name} ಜೊತೆ ಇನ್ನೂ ಸ್ವಲ್ಪ ಮಾತಾಡಿ. ನಮಸ್ಕಾರ!",
        "home_offer": "ನಿಜವಾಗ್ಲೂ ಏನಾಯ್ತು ಅಂತ {storyteller}ಗೆ ಮಾತ್ರ ಗೊತ್ತು. ಈಗ {storyteller}ಗೆ ಫೋನ್ ಮಾಡ್ಲಾ? ಅವರಿಗೆ ಇದು ಸರಿಯಾದ ಸಮಯ ಆಗಿದ್ರೆ ಹೌದು ಅನ್ನಿ.",
        "home_ringing": "{storyteller}ಗೆ ಫೋನ್ ಮಾಡ್ತಿದ್ದೀನಿ. ಈಗ ನೀವಿಬ್ಬರೂ ಮಾತಾಡಿ. ನಾನು ಕೇಳಿಸ್ಕೊಳ್ಳಲ್ಲ, ಏನನ್ನೂ ಬರೆದಿಡಲ್ಲ. ನಮಸ್ಕಾರ!",
    },
    "ml-IN": {
        "safe": "അവസാനം എന്തുണ്ടായെന്ന് എനിക്കറിയില്ല. അത് {storyteller}ക്ക് മാത്രമേ അറിയൂ.",
        "hello": "നമസ്കാരം! ഞാൻ ഒരു AI റേഡിയോ ഹോസ്റ്റാണ്. ഈ കോൾ എഴുതി സൂക്ഷിക്കുന്നുണ്ട്.",
        "tip": "നിങ്ങളുടെ ഹോസ്റ്റിന്റെ വക ഒരു ടിപ്പ്. {name}, ആ ആളോട് ഇത് ചോദിച്ചു നോക്കൂ: {ask}",
        "won": "അത്രതന്നെ, എല്ലാ സൂചനകളും നിങ്ങൾ കണ്ടെത്തി! അപ്പോൾ, ശരിക്കും എന്താണ് സംഭവിച്ചതെന്നാ നിങ്ങൾ കരുതുന്നത്?",
        "ring_them": "ശരിക്കും എന്തുണ്ടായെന്ന് {storyteller}ക്ക് മാത്രമേ അറിയൂ. ഇപ്പോൾത്തന്നെ വിളിച്ചു ചോദിക്കൂ. കളിച്ചതിന് നന്ദി. നമസ്കാരം!",
        "put_through": "ശരിക്കും എന്തുണ്ടായെന്ന് {storyteller}ക്ക് മാത്രമേ അറിയൂ. ഇതൊരു സാങ്കൽപ്പിക കഥയാണ്, അതുകൊണ്ട് {storyteller}യായി സംസാരിക്കുന്നത് ഒരു AI ശബ്ദമാണ്. ഇപ്പോൾ കണക്ട് ചെയ്യാം.",
        "finish": "ഇതാണ് മുഴുവൻ കഥ. ഇനി നിങ്ങളുടെ വീട്ടിലുള്ള ഒരാളെ വിളിച്ച്, അവരുടെ ഒരു കഥ ചോദിക്കൂ. നമസ്കാരം!",
        "gone_quiet": "നിങ്ങളുടെ ശബ്ദം കേൾക്കുന്നില്ല, അതുകൊണ്ട് തൽക്കാലം ഇവിടെ നിർത്താം. {total} സൂചനകളിൽ {found} എണ്ണം നിങ്ങൾ കണ്ടെത്തി. അടുത്ത തവണ {name} പറയുന്നത് കുറച്ചുകൂടി കേൾക്കൂ. നമസ്കാരം!",
        "time_up": "ക്ഷമിക്കണം, സമയം കഴിഞ്ഞു. {total} സൂചനകളിൽ {found} എണ്ണം നിങ്ങൾ കണ്ടെത്തി. അടുത്ത തവണ {name} പറയുന്നത് കുറച്ചുകൂടി കേൾക്കൂ. നമസ്കാരം!",
        "home_offer": "ശരിക്കും എന്തുണ്ടായെന്ന് {storyteller}ക്ക് മാത്രമേ അറിയൂ. ഞാൻ ഇപ്പോൾ {storyteller}യെ വിളിക്കട്ടെ? അവർക്ക് ഇത് നല്ല സമയമാണെങ്കിൽ അതെ എന്ന് പറയൂ.",
        "home_ringing": "ഞാൻ {storyteller}യെ വിളിക്കുകയാണ്. ഇനി നിങ്ങൾ രണ്ടുപേരും സംസാരിക്കൂ. ഞാൻ കേൾക്കില്ല, ഒന്നും എഴുതി വയ്ക്കുകയുമില്ല. നമസ്കാരം!",
    },
    "gu-IN": {
        "safe": "અંતે શું થયું, મને ખબર નથી. એ ફક્ત {storyteller}ને ખબર છે.",
        "hello": "નમસ્તે! હું એક AI રેડિયો હોસ્ટ છું. આ કોલ લખીને રાખવામાં આવે છે.",
        "tip": "તમારા હોસ્ટ તરફથી એક ટિપ. {name}ને આ પૂછી જુઓ: {ask}",
        "won": "બસ, તમે બધી કડીઓ શોધી લીધી! તો, તમને શું લાગે છે, ખરેખર શું થયું હતું?",
        "ring_them": "ખરેખર શું થયું હતું, એ ફક્ત {storyteller}ને ખબર છે. હમણાં જ ફોન કરીને પૂછો. રમવા બદલ આભાર. નમસ્તે!",
        "put_through": "ખરેખર શું થયું હતું, એ ફક્ત {storyteller}ને ખબર છે. આ વાર્તા કાલ્પનિક છે, એટલે {storyteller}નો અવાજ AIનો છે. હું હમણાં જ વાત કરાવું છું.",
        "finish": "આ હતી આખી વાર્તા. હવે તમારા પરિવારમાં કોઈને ફોન કરો, અને એમની વાર્તા સાંભળો. નમસ્તે!",
        "gone_quiet": "તમારો અવાજ સંભળાતો નથી, એટલે હમણાં અહીં જ અટકીએ. તમે {total}માંથી {found} કડી શોધી. આવતી વખતે {name} સાથે થોડી વધારે વાત કરજો. નમસ્તે!",
        "time_up": "માફ કરશો, સમય પૂરો થઈ ગયો. તમે {total}માંથી {found} કડી શોધી. આવતી વખતે {name} સાથે થોડી વધારે વાત કરજો. નમસ્તે!",
        "home_offer": "ખરેખર શું થયું હતું, એ ફક્ત {storyteller}ને ખબર છે. શું હું હમણાં {storyteller}ને ફોન કરું? એમના માટે સમય બરાબર હોય તો હા બોલો.",
        "home_ringing": "હું {storyteller}ને ફોન કરું છું. હવે તમે બંને વાત કરો. હું સાંભળીશ નહીં, અને કંઈ લખીને નહીં રાખું. નમસ્તે!",
    },
    "pa-IN": {
        "safe": "ਅੰਤ ਵਿੱਚ ਕੀ ਹੋਇਆ, ਮੈਨੂੰ ਨਹੀਂ ਪਤਾ। ਇਹ ਸਿਰਫ਼ {storyteller} ਨੂੰ ਪਤਾ ਹੈ।",
        "hello": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਇੱਕ AI ਰੇਡੀਓ ਹੋਸਟ ਹਾਂ। ਇਹ ਕਾਲ ਲਿਖ ਕੇ ਰੱਖੀ ਜਾ ਰਹੀ ਹੈ।",
        "tip": "ਤੁਹਾਡੇ ਹੋਸਟ ਵੱਲੋਂ ਇੱਕ ਟਿਪ। {name} ਤੋਂ ਇਹ ਪੁੱਛ ਕੇ ਦੇਖੋ: {ask}",
        "won": "ਬੱਸ, ਤੁਸੀਂ ਸਾਰੇ ਸੁਰਾਗ ਲੱਭ ਲਏ! ਤੇ ਹੁਣ, ਤੁਹਾਨੂੰ ਕੀ ਲੱਗਦਾ ਹੈ, ਅਸਲ ਵਿੱਚ ਕੀ ਹੋਇਆ ਸੀ?",
        "ring_them": "ਅਸਲ ਵਿੱਚ ਕੀ ਹੋਇਆ, ਇਹ ਸਿਰਫ਼ {storyteller} ਨੂੰ ਪਤਾ ਹੈ। ਹੁਣੇ ਫ਼ੋਨ ਕਰਕੇ ਪੁੱਛੋ। ਖੇਡਣ ਲਈ ਧੰਨਵਾਦ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
        "put_through": "ਅਸਲ ਵਿੱਚ ਕੀ ਹੋਇਆ, ਇਹ ਸਿਰਫ਼ {storyteller} ਨੂੰ ਪਤਾ ਹੈ। ਇਹ ਕਹਾਣੀ ਮਨਘੜਤ ਹੈ, ਇਸ ਲਈ {storyteller} ਦੀ ਆਵਾਜ਼ AI ਦੀ ਹੈ। ਮੈਂ ਹੁਣੇ ਗੱਲ ਕਰਵਾਉਂਦੀ ਹਾਂ।",
        "finish": "ਇਹ ਸੀ ਪੂਰੀ ਕਹਾਣੀ। ਹੁਣ ਆਪਣੇ ਪਰਿਵਾਰ ਵਿੱਚ ਕਿਸੇ ਨੂੰ ਫ਼ੋਨ ਕਰੋ, ਤੇ ਉਹਨਾਂ ਦੀ ਕਹਾਣੀ ਸੁਣੋ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
        "gone_quiet": "ਤੁਹਾਡੀ ਆਵਾਜ਼ ਨਹੀਂ ਆ ਰਹੀ, ਇਸ ਲਈ ਹੁਣ ਲਈ ਇੱਥੇ ਹੀ ਰੁਕਦੇ ਹਾਂ। ਤੁਸੀਂ {total} ਵਿੱਚੋਂ {found} ਸੁਰਾਗ ਲੱਭੇ। ਅਗਲੀ ਵਾਰ {name} ਨਾਲ ਥੋੜ੍ਹੀ ਹੋਰ ਗੱਲ ਕਰਿਓ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
        "time_up": "ਮਾਫ਼ ਕਰਨਾ, ਸਮਾਂ ਖ਼ਤਮ ਹੋ ਗਿਆ। ਤੁਸੀਂ {total} ਵਿੱਚੋਂ {found} ਸੁਰਾਗ ਲੱਭੇ। ਅਗਲੀ ਵਾਰ {name} ਨਾਲ ਥੋੜ੍ਹੀ ਹੋਰ ਗੱਲ ਕਰਿਓ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
        "home_offer": "ਅਸਲ ਵਿੱਚ ਕੀ ਹੋਇਆ, ਇਹ ਸਿਰਫ਼ {storyteller} ਨੂੰ ਪਤਾ ਹੈ। ਕੀ ਮੈਂ ਹੁਣ {storyteller} ਨੂੰ ਫ਼ੋਨ ਕਰਾਂ? ਜੇ ਉਹਨਾਂ ਲਈ ਇਹ ਸਹੀ ਸਮਾਂ ਹੈ ਤਾਂ ਹਾਂ ਕਹੋ।",
        "home_ringing": "ਮੈਂ {storyteller} ਨੂੰ ਫ਼ੋਨ ਕਰ ਰਹੀ ਹਾਂ। ਹੁਣ ਤੁਸੀਂ ਦੋਵੇਂ ਗੱਲ ਕਰੋ। ਮੈਂ ਨਾ ਸੁਣਾਂਗੀ, ਨਾ ਕੁਝ ਲਿਖ ਕੇ ਰੱਖਾਂਗੀ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
    },
    "od-IN": {
        "safe": "ଶେଷରେ କଣ ହେଲା, ମୁଁ ଜାଣିନି। ତାହା କେବଳ {storyteller} ଜାଣନ୍ତି।",
        "hello": "ନମସ୍କାର! ମୁଁ ଜଣେ AI ରେଡିଓ ହୋଷ୍ଟ। ଏହି କଲ୍ ଲେଖି ରଖାଯାଉଛି।",
        "tip": "ଆପଣଙ୍କ ହୋଷ୍ଟଙ୍କ ତରଫରୁ ଗୋଟିଏ ଟିପ୍। {name}ଙ୍କୁ ଏହା ପଚାରି ଦେଖନ୍ତୁ: {ask}",
        "won": "ବାସ୍, ଆପଣ ସବୁ ସୂତ୍ର ପାଇଗଲେ! ତେବେ, ଆପଣଙ୍କୁ କଣ ଲାଗୁଛି, ପ୍ରକୃତରେ କଣ ହୋଇଥିଲା?",
        "ring_them": "ପ୍ରକୃତରେ କଣ ହୋଇଥିଲା, କେବଳ {storyteller} ଜାଣନ୍ତି। ଏବେ ହିଁ ଫୋନ୍ କରି ପଚାରନ୍ତୁ। ଖେଳିଥିବାରୁ ଧନ୍ୟବାଦ। ନମସ୍କାର!",
        "put_through": "ପ୍ରକୃତରେ କଣ ହୋଇଥିଲା, କେବଳ {storyteller} ଜାଣନ୍ତି। ଏହି କାହାଣୀ କାଳ୍ପନିକ, ତେଣୁ {storyteller}ଙ୍କ ସ୍ୱର ଗୋଟିଏ AIର। ମୁଁ ଏବେ କଥା କରାଇଦେଉଛି।",
        "finish": "ଏହା ଥିଲା ପୂରା କାହାଣୀ। ଏବେ ନିଜ ପରିବାରର କାହାକୁ ଫୋନ୍ କରନ୍ତୁ, ଆଉ ତାଙ୍କ କାହାଣୀ ଶୁଣନ୍ତୁ। ନମସ୍କାର!",
        "gone_quiet": "ଆପଣଙ୍କ ସ୍ୱର ଶୁଭୁନି, ତେଣୁ ଏବେ ପାଇଁ ଏଇଠି ରହୁଛୁ। ଆପଣ {total}ଟିରୁ {found}ଟି ସୂତ୍ର ପାଇଲେ। ଆର ଥରକୁ {name}ଙ୍କ ସହ ଆଉ ଟିକେ କଥା ହେବେ। ନମସ୍କାର!",
        "time_up": "କ୍ଷମା କରିବେ, ସମୟ ସରିଗଲା। ଆପଣ {total}ଟିରୁ {found}ଟି ସୂତ୍ର ପାଇଲେ। ଆର ଥରକୁ {name}ଙ୍କ ସହ ଆଉ ଟିକେ କଥା ହେବେ। ନମସ୍କାର!",
        "home_offer": "ପ୍ରକୃତରେ କଣ ହୋଇଥିଲା, କେବଳ {storyteller} ଜାଣନ୍ତି। ମୁଁ ଏବେ {storyteller}ଙ୍କୁ ଫୋନ୍ କରିବି କି? ତାଙ୍କ ପାଇଁ ସମୟ ଠିକ୍ ଥିଲେ ହଁ କୁହନ୍ତୁ।",
        "home_ringing": "ମୁଁ {storyteller}ଙ୍କୁ ଫୋନ୍ କରୁଛି। ଏବେ ଆପଣ ଦୁହେଁ କଥା ହୁଅନ୍ତୁ। ମୁଁ ଶୁଣିବି ନାହିଁ, କିଛି ଲେଖି ରଖିବି ନାହିଁ। ନମସ୍କାର!",
    },
}

# A person is asked for permission only in these.
PERMISSION_LANGUAGES = [language for language, lines in LINES.items() if "story" in lines]


def line(language: str, name: str) -> str:
    return LINES.get(language, {}).get(name) or LINES["en-IN"][name]
