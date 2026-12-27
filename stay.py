import json
S={
'bar':["Sample made by Doondo. Photos, rooms and prices are examples; yours take their place.","Doondo തയ്യാറാക്കിയ സാമ്പിൾ. ഫോട്ടോകളും മുറികളും വിലകളും ഉദാഹരണങ്ങൾ മാത്രം; പകരം നിങ്ങളുടേത് വരും.","Doondo का बनाया नमूना। फ़ोटो, कमरे और दाम उदाहरण हैं; इनकी जगह आपके आएँगे।","Doondo உருவாக்கிய மாதிரி. படங்களும் அறைகளும் விலைகளும் எடுத்துக்காட்டுகள்; அவற்றின் இடத்தில் உங்களுடையவை வரும்.","Doondo రూపొందించిన నమూనా. ఫోటోలు, గదులు, ధరలు ఉదాహరణలు మాత్రమే; వాటి స్థానంలో మీవి వస్తాయి.","Doondo ಸಿದ್ಧಪಡಿಸಿದ ಮಾದರಿ. ಫೋಟೋಗಳು, ಕೊಠಡಿಗಳು, ಬೆಲೆಗಳು ಉದಾಹರಣೆಗಳು; ಅವುಗಳ ಜಾಗದಲ್ಲಿ ನಿಮ್ಮವು ಬರುತ್ತವೆ."],
'price':["Price and offer","വിലയും ഓഫറും","दाम और ऑफ़र","விலையும் சலுகையும்","ధర, ఆఫర్","ಬೆಲೆ ಮತ್ತು ಕೊಡುಗೆ"],
'rooms':["Rooms","മുറികൾ","कमरे","அறைகள்","గదులు","ಕೊಠಡಿಗಳು"],
'food':["Food","ഭക്ഷണം","खाना","உணவு","భోజనం","ಊಟ"],
'near':["Around us","ചുറ്റുവട്ടം","आसपास","சுற்றுப்புறம்","చుట్టుపక్కల","ಸುತ್ತಮುತ್ತ"],
'h':["Stay with a family, not in a hotel.","ഹോട്ടലിലല്ല, ഒരു കുടുംബത്തോടൊപ്പം താമസിക്കൂ.","होटल में नहीं, एक परिवार के साथ ठहरिए।","விடுதியில் அல்ல, ஒரு குடும்பத்துடன் தங்குங்கள்.","హోటల్లో కాదు, ఒక కుటుంబంతో ఉండండి.","ಹೋಟೆಲಿನಲ್ಲಲ್ಲ, ಒಂದು ಕುಟುಂಬದೊಂದಿಗೆ ತಂಗಿರಿ."],
's':["Three rooms, meals from our own kitchen, and a veranda where the day starts slowly.","മൂന്ന് മുറികൾ, ഞങ്ങളുടെ അടുക്കളയിലെ ഭക്ഷണം, തിരക്കില്ലാതെ ദിവസം തുടങ്ങാൻ ഒരു വരാന്ത.","तीन कमरे, हमारी अपनी रसोई का खाना, और एक बरामदा जहाँ दिन आराम से शुरू होता है।","மூன்று அறைகள், எங்கள் சமையலறை உணவு, நிதானமாக நாளைத் தொடங்க ஒரு திண்ணை.","మూడు గదులు, మా వంటింటి భోజనం, రోజును నెమ్మదిగా మొదలుపెట్టే వరండా.","ಮೂರು ಕೊಠಡಿಗಳು, ನಮ್ಮದೇ ಅಡುಗೆಮನೆಯ ಊಟ, ದಿನ ನಿಧಾನವಾಗಿ ಶುರುವಾಗುವ ಜಗಲಿ."],
'ask':["Ask for your dates","തീയതി അന്വേഷിക്കാം","अपनी तारीख़ें पूछें","உங்கள் தேதிகளைக் கேளுங்கள்","మీ తేదీలు అడగండి","ನಿಮ್ಮ ದಿನಾಂಕಗಳನ್ನು ಕೇಳಿ"],
'in':["Arriving","എത്തുന്ന ദിവസം","आने की तारीख़","வரும் நாள்","వచ్చే తేదీ","ಬರುವ ದಿನ"],
'n':["Nights","രാത്രികൾ","रातें","இரவுகள்","రాత్రులు","ರಾತ್ರಿಗಳು"],
'g':["Guests","അതിഥികൾ","मेहमान","விருந்தினர்கள்","అతిథులు","ಅತಿಥಿಗಳು"],
'r':["Room","മുറി","कमरा","அறை","గది","ಕೊಠಡಿ"],
'msg':["The enquiry you would receive","നിങ്ങൾക്ക് കിട്ടുന്ന അന്വേഷണം","आपको मिलने वाली पूछताछ","உங்களுக்கு வரும் விசாரணை","మీకు వచ్చే విచారణ","ನಿಮಗೆ ಬರುವ ವಿಚಾರಣೆ"],
'est':["Estimated stay","ഏകദേശ ചെലവ്","अनुमानित ख़र्च","தோராயச் செலவு","అంచనా ఖర్చు","ಅಂದಾಜು ವೆಚ್ಚ"],
'r1':["Window room","ജനാലയോരത്തെ മുറി","खिड़की वाला कमरा","சன்னலோர அறை","కిటికీ గది","ಕಿಟಕಿ ಕೊಠಡಿ"],
'r2':["Family room","കുടുംബ മുറി","पारिवारिक कमरा","குடும்ப அறை","కుటుంబ గది","ಕುಟುಂಬ ಕೊಠಡಿ"],
'r3':["Garden room","പൂന്തോട്ടത്തിനരികിലെ മുറി","बग़ीचे वाला कमरा","தோட்ட அறை","తోట గది","ತೋಟದ ಕೊಠಡಿ"],
'd1':["For two. Wooden walls, morning light and an attached bathroom.","രണ്ടു പേർക്ക്. തടിച്ചുവരുകൾ, പുലർവെളിച്ചം, മുറിയോടു ചേർന്ന കുളിമുറി.","दो लोगों के लिए। लकड़ी की दीवारें, सुबह की रोशनी और साथ जुड़ा स्नानघर।","இருவருக்கு. மரச் சுவர்கள், காலை வெளிச்சம், இணைந்த குளியலறை.","ఇద్దరికి. చెక్క గోడలు, ఉదయపు వెలుగు, గదికి ఆనుకున్న స్నానాల గది.","ಇಬ್ಬರಿಗೆ. ಮರದ ಗೋಡೆಗಳು, ಬೆಳಗಿನ ಬೆಳಕು, ಹೊಂದಿಕೊಂಡ ಸ್ನಾನಗೃಹ."],
'd2':["For four. A large bed, two extra mattresses and space for children to play.","നാലു പേർക്ക്. വലിയ കട്ടിൽ, രണ്ട് അധിക മെത്തകൾ, കുട്ടികൾക്ക് കളിക്കാൻ ഇടം.","चार लोगों के लिए। बड़ा पलंग, दो अतिरिक्त गद्दे और बच्चों के खेलने की जगह।","நால்வருக்கு. பெரிய கட்டில், இரண்டு கூடுதல் மெத்தைகள், குழந்தைகள் விளையாட இடம்.","నలుగురికి. పెద్ద మంచం, రెండు అదనపు పరుపులు, పిల్లలు ఆడుకోవడానికి చోటు.","ನಾಲ್ವರಿಗೆ. ದೊಡ್ಡ ಮಂಚ, ಎರಡು ಹೆಚ್ಚುವರಿ ಹಾಸಿಗೆ, ಮಕ್ಕಳು ಆಡಲು ಜಾಗ."],
'd3':["For two. Opens to the trees, with a writing table by the window.","രണ്ടു പേർക്ക്. മരങ്ങൾക്കിടയിലേക്ക് തുറക്കുന്ന ജനാല, അരികിൽ എഴുത്തുമേശ.","दो लोगों के लिए। पेड़ों की ओर खुलती खिड़की, पास में लिखने की मेज़।","இருவருக்கு. மரங்களை நோக்கித் திறக்கும் சன்னல், அருகில் எழுத்து மேசை.","ఇద్దరికి. చెట్ల వైపు తెరుచుకునే కిటికీ, పక్కనే రాత బల్ల.","ಇಬ್ಬರಿಗೆ. ಮರಗಳತ್ತ ತೆರೆಯುವ ಕಿಟಕಿ, ಪಕ್ಕದಲ್ಲಿ ಬರೆಯುವ ಮೇಜು."],
'pn':["a night","ഒരു രാത്രിക്ക്","प्रति रात","ஓர் இரவுக்கு","ఒక రాత్రికి","ಒಂದು ರಾತ್ರಿಗೆ"],
'fh':["Whatever the kitchen is making today","ഇന്ന് അടുക്കളയിൽ എന്താണോ, അത്","आज रसोई में जो बन रहा है, वही","இன்று சமையலறையில் என்னவோ, அதுவே","ఈ రోజు వంటింట్లో ఏది ఉంటే అది","ಇಂದು ಅಡುಗೆಮನೆಯಲ್ಲಿ ಏನಿದೆಯೋ ಅದೇ"],
'm1':["Morning","രാവിലെ","सुबह","காலை","ఉదయం","ಬೆಳಿಗ್ಗೆ"],
'm2':["Noon","ഉച്ചയ്ക്ക്","दोपहर","மதியம்","మధ్యాహ్నం","ಮಧ್ಯಾಹ್ನ"],
'm3':["Evening","വൈകിട്ട്","शाम","மாலை","సాయంత్రం","ಸಂಜೆ"],
'm4':["Night","രാത്രി","रात","இரவு","రాత్రి","ರಾತ್ರಿ"],
'f1':["Appam with vegetable stew, or puttu and kadala","അപ്പവും വെജിറ്റബിൾ സ്റ്റൂവും, അല്ലെങ്കിൽ പുട്ടും കടലയും","सब्ज़ी के स्टू के साथ अप्पम, या पुट्टु और कडला करी","காய்கறி ஸ்டூவுடன் ஆப்பம், அல்லது புட்டும் கடலையும்","వెజిటబుల్ స్టూతో అప్పం, లేదా పుట్టు, కడల కూర","ತರಕಾರಿ ಸ್ಟೂ ಜೊತೆ ಅಪ್ಪಂ, ಅಥವಾ ಪುಟ್ಟು ಮತ್ತು ಕಡಲೆ"],
'f2':["Rice with four curries; fish if you ask the day before","ചോറും നാല് കറികളും; തലേന്ന് പറഞ്ഞാൽ മീനും","चावल और चार तरह की सब्ज़ी; एक दिन पहले कहें तो मछली भी","சோறும் நான்கு கறிகளும்; முந்தைய நாள் சொன்னால் மீனும்","అన్నం, నాలుగు కూరలు; ముందు రోజు చెబితే చేప కూడా","ಅನ್ನ ಮತ್ತು ನಾಲ್ಕು ಬಗೆಯ ಪಲ್ಯ; ಹಿಂದಿನ ದಿನ ಹೇಳಿದರೆ ಮೀನೂ ಸಿಗುತ್ತದೆ"],
'f3':["Tea and banana fritters on the veranda","വരാന്തയിൽ ചായയും പഴംപൊരിയും","बरामदे में चाय और केले के पकौड़े","திண்ணையில் தேநீரும் பழம்பொரியும்","వరండాలో టీ, అరటిపండు బజ్జీలు","ಜಗಲಿಯಲ್ಲಿ ಚಹಾ ಮತ್ತು ಬಾಳೆಹಣ್ಣಿನ ಬಜ್ಜಿ"],
'f4':["Chapati and curry, early or late as you like","ചപ്പാത്തിയും കറിയും, നിങ്ങൾക്ക് ഇഷ്ടമുള്ള സമയത്ത്","चपाती और सब्ज़ी, जब आप चाहें","சப்பாத்தியும் குழம்பும், நீங்கள் விரும்பும் நேரத்தில்","చపాతీ, కూర, మీకు నచ్చిన సమయానికి","ಚಪಾತಿ ಮತ್ತು ಪಲ್ಯ, ನಿಮಗೆ ಬೇಕಾದ ಹೊತ್ತಿಗೆ"],
'nh':["Close enough to reach, far enough to rest","എത്താൻ എളുപ്പം, വിശ്രമിക്കാൻ ശാന്തം","पहुँचना आसान, ठहरना सुकून भरा","வந்து சேர எளிது, ஓய்வெடுக்க அமைதி","చేరుకోవడం సులువు, సేద తీరడానికి ప్రశాంతం","ತಲುಪಲು ಸುಲಭ, ವಿಶ್ರಾಂತಿಗೆ ಪ್ರಶಾಂತ"],
'a1':["Bus stand and shops","ബസ് സ്റ്റാൻഡും കടകളും","बस अड्डा और दुकानें","பேருந்து நிலையமும் கடைகளும்","బస్టాండ్, దుకాణాలు","ಬಸ್ ನಿಲ್ದಾಣ ಮತ್ತು ಅಂಗಡಿಗಳು"],
'a2':["Sunset walk","സൂര്യാസ്തമയം കാണാൻ നടക്കാവുന്ന ദൂരം","सूर्यास्त की सैर","சூரிய அஸ்தமனம் காணும் நடை","సూర్యాస్తమయ నడక","ಸೂರ್ಯಾಸ್ತದ ನಡಿಗೆ"],
'a3':["Railway station","റെയിൽവേ സ്റ്റേഷൻ","रेलवे स्टेशन","ரயில் நிலையம்","రైల్వే స్టేషన్","ರೈಲು ನಿಲ್ದಾಣ"],
'min':["min","മിനിറ്റ്","मिनट","நிமிடம்","నిమిషాలు","ನಿಮಿಷ"],
'gd':["Good to know","അറിഞ്ഞിരിക്കാൻ","जानने की बातें","தெரிந்துகொள்ள","తెలుసుకోవాల్సినవి","ತಿಳಿದಿರಲಿ"],
'k1':["Arrive from 12 noon, leave by 11 in the morning","ഉച്ചയ്ക്ക് 12 മുതൽ എത്താം; രാവിലെ 11-നകം ഇറങ്ങണം","दोपहर 12 बजे से आएँ, सुबह 11 बजे तक निकलें","மதியம் 12 மணி முதல் வரலாம்; காலை 11 மணிக்குள் புறப்படவும்","మధ్యాహ్నం 12 నుంచి రావచ్చు; ఉదయం 11 లోపు బయలుదేరాలి","ಮಧ್ಯಾಹ್ನ 12ರಿಂದ ಬರಬಹುದು; ಬೆಳಿಗ್ಗೆ 11ರೊಳಗೆ ಹೊರಡಬೇಕು"],
'k2':["Parking inside the gate, Wi-Fi and hot water","ഗേറ്റിനകത്ത് പാർക്കിങ്, വൈഫൈ, ചൂടുവെള്ളം","गेट के अंदर पार्किंग, वाई-फ़ाई और गरम पानी","வளாகத்துக்குள் வாகன நிறுத்தம், வைஃபை, வெந்நீர்","గేటు లోపల పార్కింగ్, వైఫై, వేడి నీళ్లు","ಗೇಟಿನ ಒಳಗೆ ಪಾರ್ಕಿಂಗ್, ವೈಫೈ, ಬಿಸಿನೀರು"],
'k3':["Children are welcome; please ask us about pets","കുട്ടികൾക്ക് സ്വാഗതം; വളർത്തുമൃഗങ്ങളുണ്ടെങ്കിൽ മുൻകൂട്ടി ചോദിക്കുക","बच्चों का स्वागत है; पालतू जानवर हों तो पहले पूछ लें","குழந்தைகளை வரவேற்கிறோம்; செல்லப்பிராணிகள் பற்றி முன்பே கேளுங்கள்","పిల్లలకు స్వాగతం; పెంపుడు జంతువుల గురించి ముందుగా అడగండి","ಮಕ್ಕಳಿಗೆ ಸ್ವಾಗತ; ಸಾಕುಪ್ರಾಣಿಗಳ ಬಗ್ಗೆ ಮೊದಲೇ ಕೇಳಿ"],
}
from txt import C
for k in('own','once','o1','o2','o3','o4','o5','want','lang'): S[k]=C[k]
for k,v in S.items(): assert len(v)==6 and all(v),k
U='https://images.unsplash.com/photo-'
P={'hero':'1723361581458-674aebf338e7','r1':'1606764248618-b62cb9ed6474','r2':'1793839172095-a8e533e81a54','r3':'1609799421698-5f854dea5ab2','food':'1789993494855-1f89bb27fecb','sun':'1755547926155-a6368d227732','ver':'1585839402483-d3851cdf6866'}
def img(k,alt,sizes,lazy=True,ws=(640,1080,1800)):
    f=lambda w:f'{U}{P[k]}?auto=format&fit=max&q=72&w={w}'
    return f'<img src="{f(ws[1])}" srcset="{", ".join(f(w)+f" {w}w" for w in ws)}" sizes="{sizes}" alt="{alt}"{" loading=lazy" if lazy else " fetchpriority=high"}>'
F=['Anek+Latin','Anek+Malayalam','Anek+Devanagari','Anek+Tamil','Anek+Telugu','Anek+Kannada']
def room(i,p): return f'''<article class="rm"><figure>{img('r%d'%i,'','(max-width:800px) 100vw, 58vw')}</figure><div><h3 data-t="r{i}"></h3><p data-t="d{i}"></p><p class="rate"><b>₹{p:,}</b> <span data-t="pn"></span></p><a class="ln" href="#ask" data-room="{i}" data-t="ask"></a></div></article>'''
H=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Homestay sample by Doondo</title>
<link rel="preconnect" href="https://images.unsplash.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?{'&'.join('family='+f+':wdth,wght@75..125,400..700' for f in F)}&display=swap" rel="stylesheet">
<style>
:root{{--ink:#17302a;--leaf:#225c4a;--wall:#fbfcfb;--mist:#e6eeea;--turmeric:#eab32c;--indigo:#234a73}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth;scroll-padding-top:70px}}body{{margin:0;background:var(--wall);color:var(--ink);font:18px/1.6 "Anek Latin","Anek Malayalam","Anek Devanagari","Anek Tamil","Anek Telugu","Anek Kannada",system-ui,sans-serif}}
img{{display:block;width:100%;height:100%;object-fit:cover}}figure{{margin:0;background:var(--mist)}}h1,h2,h3{{font-stretch:112%;font-weight:600;line-height:1.16;margin:0;text-wrap:balance}}p{{margin:0}}a{{color:inherit}}
a:focus-visible,select:focus-visible,input:focus-visible,button:focus-visible{{outline:3px solid var(--indigo);outline-offset:3px}}
.note{{background:var(--indigo);color:#fff;font-size:15px;line-height:1.4;padding:10px clamp(18px,4vw,56px);display:flex;gap:10px 24px;flex-wrap:wrap;align-items:center;justify-content:space-between}}.note span{{flex:1 1 260px;max-width:78ch}}
nav{{position:sticky;top:0;z-index:9;background:var(--wall);display:flex;align-items:center;gap:8px 26px;padding:12px clamp(18px,4vw,56px)}}nav b{{font-stretch:112%;font-weight:600;font-size:21px;line-height:1.2;margin-right:auto;overflow-wrap:anywhere}}nav a{{text-decoration:none;padding:8px 0}}nav a:hover,.ln:hover{{color:var(--leaf);text-decoration:underline;text-underline-offset:5px}}
select,input{{font:inherit;color:inherit;background:#fff;border:1.5px solid #9db3aa;border-radius:4px;padding:9px 11px;min-height:46px;width:100%}}nav select{{width:auto}}
.hero{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.86fr);min-height:min(82vh,760px)}}.hero .t{{padding:clamp(34px,6vw,90px) clamp(18px,4vw,56px);align-self:end}}h1{{font-size:clamp(42px,6.1vw,88px)}}:lang(ml) h1,:lang(ta) h1,:lang(te) h1,:lang(kn) h1{{font-size:clamp(34px,4.6vw,66px);line-height:1.25}}.hero p{{font-size:21px;max-width:34ch;margin:26px 0 32px}}.hero figure{{min-height:420px}}
.btn{{display:inline-block;background:var(--turmeric);color:#20180a;font-weight:600;text-decoration:none;padding:13px 26px;border-radius:4px;border:0;font-size:18px}}
.pad{{padding:clamp(64px,9vw,128px) clamp(18px,4vw,56px)}}h2{{font-size:clamp(32px,4.4vw,60px);max-width:18ch}}
.rm{{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:clamp(20px,4vw,64px);align-items:end;margin-top:clamp(40px,6vw,84px)}}.rm figure{{aspect-ratio:3/2;overflow:hidden}}.rm:nth-of-type(2){{grid-template-columns:minmax(0,1fr) minmax(0,1.5fr)}}.rm:nth-of-type(2) figure{{order:2}}.rm h3{{font-size:clamp(25px,2.6vw,36px);margin-bottom:12px}}.rm p{{max-width:36ch}}.rate{{margin:18px 0 10px!important}}.rate b{{font-size:27px;font-weight:600}}.ln{{font-weight:600;display:inline-block;padding:8px 0;text-underline-offset:5px}}
.food{{background:var(--leaf);color:#fff;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr)}}.food dl{{margin:36px 0 0;display:grid;grid-template-columns:auto 1fr;gap:16px 28px;max-width:58ch}}dt{{color:#f6cf6a;font-weight:600}}dd{{margin:0}}.food figure{{min-height:380px}}
.near{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(28px,5vw,80px);align-items:start}}table{{border-collapse:collapse;width:100%;font-size:20px}}td{{padding:15px 0;border-bottom:1px solid #b9cbc3}}td:last-child{{text-align:right;white-space:nowrap;font-weight:600;padding-left:18px}}.near ul{{padding-left:1.15em;margin:14px 0 0}}.near h3{{font-size:23px;margin-top:38px}}
.sun{{height:clamp(260px,46vw,620px)}}
.ask{{background:var(--mist);display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:clamp(28px,5vw,80px)}}form{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:32px}}label{{font-weight:600;font-size:16px}}label input,label select{{margin-top:6px;font-weight:400;font-size:18px}}.slip{{background:#fff;padding:clamp(22px,3vw,38px);align-self:end;border-radius:4px}}.slip h3{{font-size:20px;margin-bottom:16px}}.slip pre{{font:inherit;white-space:pre-wrap;margin:0;font-size:19px;overflow-wrap:anywhere}}.slip output{{display:block;margin-top:20px;font-size:32px;font-weight:600;font-stretch:112%}}.slip small{{font-size:16px}}
.offer{{background:var(--indigo);color:#fff;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(28px,5vw,80px)}}.pr{{font-size:clamp(60px,9vw,124px);line-height:1;font-weight:600;font-stretch:112%;margin:30px 0 12px}}.offer li{{margin-bottom:12px}}.offer ul{{margin:0 0 28px;padding-left:1.15em}}.offer li:first-child{{font-weight:600;font-size:22px;line-height:1.4}}
footer{{padding:26px clamp(18px,4vw,56px);font-size:15px}}
@media(max-width:800px){{.hero,.rm,.rm:nth-of-type(2),.food,.near,.ask,.offer{{grid-template-columns:minmax(0,1fr)}}.hero figure{{order:-1;min-height:0;height:56vh}}.hero{{min-height:0}}.rm:nth-of-type(2) figure{{order:0}}.rm figure{{margin:0 -18px}}nav a{{display:none}}.food figure{{order:-1;min-height:0;aspect-ratio:3/2}}}}
@media(max-width:460px){{form{{grid-template-columns:1fr}}}}@media(prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
</style></head><body>
<div class="note"><span data-t="bar"></span><a href="#offer" data-t="price"></a></div>
<nav><b class="nm"></b><a href="#rooms" data-t="rooms"></a><a href="#food" data-t="food"></a><a href="#near" data-t="near"></a><select id="l"></select></nav>
<header class="hero"><div class="t"><h1 data-t="h"></h1><p data-t="s"></p><a class="btn" href="#ask" data-t="ask"></a></div><figure>{img('hero','','(max-width:800px) 100vw, 46vw',False)}</figure></header>
<main>
<section class="pad" id="rooms"><h2 data-t="rooms"></h2>{room(1,2400)}{room(2,3600)}{room(3,2800)}</section>
<section class="food" id="food"><div class="pad"><h2 data-t="fh"></h2><dl>{''.join(f'<dt data-t="m{i}"></dt><dd data-t="f{i}"></dd>' for i in range(1,5))}</dl></div><figure>{img('food','','(max-width:800px) 100vw, 52vw')}</figure></section>
<section class="pad near" id="near"><h2 data-t="nh"></h2><div><table><tr><td data-t="a2"></td><td>10 <span data-t="min"></span></td></tr><tr><td data-t="a1"></td><td>15 <span data-t="min"></span></td></tr><tr><td data-t="a3"></td><td>50 <span data-t="min"></span></td></tr></table><h3 data-t="gd"></h3><ul><li data-t="k1"></li><li data-t="k2"></li><li data-t="k3"></li></ul></div></section>
<figure class="sun">{img('sun','','100vw')}</figure>
<section class="pad ask" id="ask"><div><h2 data-t="ask"></h2><form id="f"><label><span data-t="in"></span><input type="date" id="fi"></label><label><span data-t="n"></span><input type="number" id="fn" min="1" max="30" value="2"></label><label><span data-t="g"></span><input type="number" id="fg" min="1" max="12" value="2"></label><label><span data-t="r"></span><select id="fr"></select></label></form></div><div class="slip"><h3 data-t="msg"></h3><pre id="o"></pre><output id="e" for="fi fn fg fr"></output><small data-t="est"></small></div></section>
<section class="pad offer" id="offer"><div><h2 data-t="own"></h2><p class="pr">₹9,999</p><p data-t="once"></p></div><div><ul><li data-t="o4"></li><li data-t="o3"></li><li data-t="o1"></li><li data-t="o2"></li><li data-t="o5"></li></ul><a class="btn" id="m" data-t="want"></a></div></section></main>
<footer>Doondo, <a href="mailto:hello@doondo.co.in">hello@doondo.co.in</a>. Sample photos from <a href="https://unsplash.com" rel="noopener">Unsplash</a>: Anya Idris, Cole Ciarlello, Clay Banks, Perla de los Santos, Zoshua Colah, Vivek Kuppa.</footer>
<script>const S={json.dumps(S,ensure_ascii=False)},K=['en','ml','hi','ta','te','kn'],N=['English','മലയാളം','हिन्दी','தமிழ்','తెలుగు','ಕನ್ನಡ'],PR=[2400,3600,2800],$=i=>document.getElementById(i),q=new URLSearchParams(location.search),co=(q.get('co')||'').trim().slice(0,60),nm=co||'Green Valley Homestay';
let i=Math.max(0,K.indexOf(q.get('lang')||'en')),rm=0;const t=k=>S[k][i],sel=$('l'),d=new Date(Date.now()+7*864e5);N.forEach((n,x)=>sel.add(new Option(n,x)));$('fi').value=new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10);
document.querySelectorAll('.nm').forEach(e=>e.textContent=nm);
function calc(){{const n=Math.max(1,+$('fn').value||1),v=$('fi').value,ds=v?new Date(v+'T12:00').toLocaleDateString(K[i]+'-IN',{{day:'numeric',month:'long',year:'numeric'}}):'';rm=+$('fr').value;$('o').textContent=[nm,t('in')+': '+ds,t('n')+': '+n,t('g')+': '+Math.max(1,+$('fg').value||1),t('r')+': '+t('r'+(rm+1))].join('\\n');$('e').textContent='₹'+(n*PR[rm]).toLocaleString('en-IN')}}
function draw(){{document.documentElement.lang=K[i];document.title=nm;sel.value=i;sel.setAttribute('aria-label',t('lang'));document.querySelectorAll('[data-t]').forEach(e=>e.textContent=t(e.dataset.t));$('fr').replaceChildren(...[0,1,2].map(x=>new Option(t('r'+(x+1)),x)));$('fr').value=rm;$('m').href='mailto:hello@doondo.co.in?subject='+encodeURIComponent('Website for '+nm)+'&body='+encodeURIComponent('Hello Doondo,\\n\\nWe would like this website for '+nm+'.\\n');calc()}}
sel.onchange=()=>{{i=+sel.value;draw()}};$('f').addEventListener('input',calc);$('f').addEventListener('submit',e=>e.preventDefault());document.querySelectorAll('[data-room]').forEach(a=>a.addEventListener('click',()=>{{$('fr').value=a.dataset.room-1;calc()}}));draw()</script></body></html>'''
open('public/stay/index.html','w',encoding='utf8').write(H)
