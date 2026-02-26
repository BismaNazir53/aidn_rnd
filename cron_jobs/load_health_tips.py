import asyncio
from db import get_db_conn  # uses your shared Mongo connection logic
from logging_config import logger

# Sample tips — just a few shown here. You should paste the full list of 100.
rotatingHealthTips = [
    # DAYS 1-20: ENERGY TIPS
    {
        "day_number": 1,
        "category": "energy",
        "message":  "Want to feel more energized without reaching for another coffee? ☀️ Here's a simple trick: drink a full glass of water when you start your day!\n\nYour body loses about a pound of water overnight, so rehydrating kickstarts your metabolism and brain function. How’s your energy usually? I'm curious about your routine! 💧"
    },
    {
        "day_number": 2,
        "category": "energy", 
        "message": "Need a quick energy lift? 🌟 Try this: do 10 jumping jacks or squats right where you are! Just 60 seconds of movement gets your blood pumping and can give you 2+ hours of natural energy.\n\nIt’s like a reset button for your body! Do you have a go-to move when you need a boost? 💪"
    },
    {
        "day_number": 3,
        "category": "energy",
        "message": "Here’s an energy secret that changed everything for me: eat protein early in your day. ☀️ Think eggs, Greek yogurt, or even a protein smoothie.\n\nIt keeps your blood sugar stable instead of the rollercoaster that comes with just carbs or coffee.What’s your typical breakfast like? 🍳"
    },
    {
        "day_number": 4,
        "category": "energy",
        "message": "Quick energy hack! ⚡ When you start feeling tired, step outside for just 2-3 minutes and take some deep breaths. Fresh air and natural light work like magic to wake up your brain - it's basically free energy!\n\nPlus, most of us spend way too much time indoors anyway.How often do you actually get outside during your day? 🌿"
    },
    {
        "day_number": 5,
        "category": "energy",
        "message": "Let's talk about energy vampires! 🧛‍♀️ I'm talking about those foods that give you a quick boost then crash you hard - pastries, candy, sugary drinks.\n\nInstead, try nuts, apple with peanut butter, or Greek yogurt when you need a snack. Your energy will actually last! What snacks make you feel amazing vs. completely drained? 🥜"
    },
    {
        "day_number": 6,
        "category": "energy",
        "message":  "Motivation boost! 🌅 Before diving into your day, pause and say three things you're grateful for out loud. Gratitude reduces stress hormones and can boost your mental energy for hours.\n\nIt's like starting your day with a smile instead of stress! What are you grateful for right now? 💚"
    },
    {
        "day_number": 7,
        "category": "energy",
        "message": "Energy timing hack! ⏰ Did you know most people have natural energy peaks around 10 AM and 6 PM? Try scheduling your hardest tasks during these windows and save the easier stuff for your natural dips (usually 1-3 PM).\n\nWork with your body instead of fighting it! When do you feel most naturally energetic during the day? 🔋"
    },
    {
        "day_number": 8,
        "category": "energy",
        "message": "Posture = power! 💪 I just caught myself slouching while typing this, and it reminded me - bad posture actually reduces your lung capacity by 30%! Less oxygen to your brain = less energy.\n\nSit up straight, roll those shoulders back, and take three deep breaths. Feel that difference? How's your posture right now, honestly? 😊"
    },
    {
        "day_number": 9,
        "category": "energy",
        "message": "Power nap wisdom! 😴 If you're dragging and can squeeze in a nap, keep it to 10-20 minutes max and avoid napping after 3 PM.\n\nThe sweet spot gives you alertness without grogginess and won't mess up your nighttime sleep. Set that alarm though - 30+ minutes and you'll wake up feeling worse! Are you a napper or does it make you groggier? 💤"
    },
    {
        "day_number": 10,
        "category": "energy",
        "message": "The laughter prescription! 😂 This might sound silly, but laughter literally releases energy-boosting endorphins and increases oxygen flow throughout your body.\n\nWatch a funny video, call someone who makes you giggle, or just smile at something ridiculous. Even fake laughing works! What never fails to make you laugh? I need new material! 🤣"
    },
    {
        "day_number": 11,
        "category": "energy",
        "message": "Hydration upgrade! 💧 Add a pinch of sea salt or a squeeze of lemon to your water - it helps your body actually absorb and use the water better, especially if you're active or drink a lot of coffee.\n\nPlain water is great, but enhanced water works even better for sustained energy! Do you like flavored water or prefer it plain? 🍋"
    },
    {
        "day_number": 12,
        "category": "energy",
        "message": "Cold water wake-up call! 🚿 End your shower with 30 seconds of cold water (or splash cold water on your face and wrists). Cold exposure increases alertness, boosts circulation, and can give you natural energy that lasts for hours.\n\nIt's uncomfortable for 30 seconds but energizing all day! Have you ever tried cold therapy? 🧊"
    },
    {
        "day_number": 13,
        "category": "energy",
        "message": "Breathe your way to energy! 🫁 Try the 4-4-4 breathing pattern: breathe in for 4 counts, hold for 4, breathe out for 4. Do this 4 times when you feel sluggish.\n\nDeep breathing increases oxygen to your brain and can instantly boost alertness. It's like giving your brain a shot of espresso, naturally! How often do you pay attention to your breathing? 💨"
    },
    {
        "day_number": 14,
        "category": "energy",
        "message": "Green tea switch! 🍵 If you're a coffee person, try swapping one cup for green tea. Green tea has caffeine plus L-theanine, which gives you calm, focused energy without the jitters or crash.\n\nIt's like coffee's chill cousin that keeps you steady all day! Are you team coffee, team tea, or team both? ☕"
    },
    {
        "day_number": 15,
        "category": "energy",
        "message": "Iron check! 🩸 Low iron is one of the most common causes of fatigue. Iron-rich foods include spinach, lean meat, beans, and dark chocolate (yes, really!).\n\nPair them with vitamin C foods like citrus or bell peppers to boost absorption. When did you last get your iron levels checked? 🥩"
    },
    {
        "day_number": 16,
        "category": "energy",
        "message": "B-vitamin boost! ⚡ B vitamins are like spark plugs for your energy production. You'll find them in whole grains, eggs, leafy greens, and nutritional yeast.\n\nIf you're vegetarian or stressed a lot, you might need extra B vitamins to keep your energy steady. What's your favorite B-vitamin rich food? 🥚"
    },
    {
        "day_number": 17,
        "category": "energy",
        "message": "Desk stretches for energy! 🤸‍♀️ Every hour, do arm circles, neck rolls, and twist your spine left and right while seated. Sitting all day restricts blood flow and makes you feel sluggish.\n\nThese mini-movements get your circulation going and your energy flowing again! What's your favorite desk stretch? 💺"
    },
    {
        "day_number": 18,
        "category": "energy",
        "message": "Music therapy! 🎵 Put on an upbeat song and really listen to it - or better yet, sing along! Music directly affects your nervous system and can instantly boost mood and energy.\n\nIt's like a natural antidepressant that works in 3 minutes. What song always gets you pumped up? 🎤"
    },
    {
        "day_number": 19,
        "category": "energy",
        "message": "Strategic snacking! 🍎 If you need an afternoon snack, try combining protein + healthy fat + a little carb. Think apple slices with almond butter, or berries with Greek yogurt.\n\nThis combo gives you quick energy that actually lasts instead of spiking and crashing. What's your go-to healthy snack? 🥜"
    },
    {
        "day_number": 20,
        "category": "energy",
        "message": "Energy tracking experiment! 📊 For one week, write down your energy level (1-10) every few hours and what you ate, how you slept, and your stress level.\n\nYou might discover patterns you never noticed! Your body is always giving you information - you just have to listen. Have you ever tracked how different things affect your energy? 📝"
    },

    # DAYS 21-40: SLEEP TIPS
    {
        "day_number": 21,
        "category": "sleep",
        "message": "Let's talk about your phone and sleep! 📱 I know, I know, we've all heard this before, but here's why it actually matters: that blue light literally tricks your brain into thinking it's noon and blocks melatonin production.\n\nTry putting your phone in another room (or at least across the room) an hour before bed. What do you usually do right before sleep? 🌙"
    },
    {
        "day_number": 22,
        "category": "sleep",
        "message": "Temperature check! 🌡️ Your bedroom might be sabotaging your sleep if it's too warm. Try setting it to 65-68°F tonight - yes, cooler than you think! Your body needs to drop a few degrees to fall into deep sleep, and a cool room helps this happen naturally.\n\nDo you sleep better when it's warm and cozy or cool and crisp? 🥶"
    },
    {
        "day_number": 23,
        "category": "sleep",
        "message": "Morning sunlight = tonight's sleep! 🌅 Get some sunlight in your eyes within the first hour of waking up (no sunglasses needed, but don't stare directly at the sun!).\n\nThis simple act sets your internal clock and helps you feel naturally tired at the right time tonight. It's like programming your brain for better sleep! How much sunlight do you typically get in the morning? ☀️"
    },
    {
        "day_number": 24,
        "category": "sleep",
        "message": "Breathing your way to sleep! 🫁 Try the 4-7-8 technique when you can't fall asleep: breathe in for 4 counts, hold for 7, slowly breathe out for 8. Repeat 3-4 times.\n\nThis activates your 'rest and digest' nervous system and can help quiet a racing mind. What usually helps you wind down when your brain won't turn off? 😴"
    },
    {
        "day_number": 25,
        "category": "sleep",
        "message": "Caffeine confession time! ☕ Even if afternoon coffee doesn't keep you awake, it might be sneakily reducing your deep sleep quality by up to 20%.\n\nTry cutting off caffeine after 2 PM for a week and see how you feel. I know, I know - but maybe try herbal tea instead? How late in the day do you usually have caffeine? 🤔"
    },
    {
        "day_number": 26,
        "category": "sleep",
        "message": "Creating your sleep cave! 🏠 Make your bedroom as dark as possible - even tiny lights from electronics can mess with your sleep. Try blackout curtains, an eye mask, or just covering those little LED lights.\n\nYour brain produces way more melatonin in complete darkness. How dark is your room at night on a scale of 1-10? 🌑"
    },
    {
        "day_number": 27,
        "category": "sleep",
        "message": "Consistency is king! 📅 Going to bed and waking up at roughly the same time every day (yes, even weekends) helps your body develop a natural rhythm.\n\nIt might feel boring, but after about a week, you'll probably find yourself getting tired and waking up naturally at the right times. Are you pretty consistent with your sleep schedule or all over the place? ⏰"
    },
    {
        "day_number": 28,
        "category": "sleep",
        "message": "The worry dump! 🧠 Racing thoughts keeping you awake? Try this: earlier in the day, spend 10 minutes writing down everything you're worried about and any potential solutions.\n\nThis 'worry time' helps your brain feel like it's dealt with issues so it can let go at bedtime. Do you find your mind tends to race when you're trying to sleep? 💭"
    },
    {
        "day_number": 29,
        "category": "sleep",
        "message": "Move to snooze! 🏃‍♀️ Regular movement during the day helps you fall asleep faster and get deeper sleep, but avoid intense workouts within 3 hours of bedtime - they can be too energizing.\n\nEven a 10-minute walk counts!Your body was made to move, and good sleep is the reward. When do you prefer to get your movement in? 💪"
    },
    {
        "day_number": 30,
        "category": "sleep",
        "message": "Magnesium magic! 🌿 This mineral helps your muscles and nervous system relax. Try magnesium-rich foods like almonds, spinach, or dark chocolate with dinner, or consider a supplement (check with your healthcare provider first).\n\nMany people notice calmer, deeper sleep within a few days. Have you ever experimented with natural sleep helpers? 🥜"
    },
    {
        "day_number": 31,
        "category": "sleep",
        "message": "The 3-2-1 rule! ⏰ No food 3 hours before bed, no liquids 2 hours before bed, no screens 1 hour before bed.\n\nThis gives your body time to digest, reduces middle-of-night bathroom trips, and lets your brain start producing sleep hormones naturally. Which of these is hardest for you to follow? 🍽️"
    },
    {
        "day_number": 32,
        "category": "sleep",
        "message": "White noise or silence? 🔇 Some people sleep better with consistent background noise (fan, white noise machine, or app), while others need complete silence.\n\nThe key is consistency - your brain learns to associate your chosen sound environment with sleep time. What's your ideal sleep soundtrack? 🎵"
    },
    {
        "day_number": 33,
        "category": "sleep",
        "message": "Pillow talk! 🛏️ Your pillow should keep your head aligned with your spine - not too high, not too flat. Side sleepers usually need thicker pillows, back sleepers need medium, stomach sleepers need thin ones.\n\nA good pillow can be the difference between waking up refreshed vs. with a stiff neck! When did you last replace your pillow? 💤"
    },
    {
        "day_number": 34,
        "category": "sleep",
        "message": "Weekend sleep debt! 😴 Sleeping in on weekends feels good but can actually mess up your sleep schedule for the whole week. Try to keep your wake time within an hour of your weekday schedule, even on weekends.\n\nYour body will thank you Monday morning! Are you a weekend sleep-in person or early riser? 📅"
    },
    {
        "day_number": 35,
        "category": "sleep",
        "message": "Bedroom sanctuary! 🕯️ Use your bedroom only for sleep and intimacy - no work, no TV, no stressful conversations. This trains your brain to associate your bedroom with relaxation and sleep.\n\nMake it a peaceful retreat that you actually look forward to entering! What's currently in your bedroom that maybe shouldn't be? 🏠"
    },
    {
        "day_number": 36,
        "category": "sleep",
        "message": "Progressive muscle relaxation! 💆‍♀️ Starting with your toes, tense each muscle group for 5 seconds, then completely relax. Work your way up to your head.\n\nThis technique helps release physical tension and signals to your nervous system that it's time to rest. Where do you hold tension at the end of the day? 🦶"
    },
    {
        "day_number": 37,
        "category": "sleep",
        "message": "Lavender love! 💜 The scent of lavender has been shown to reduce anxiety and improve sleep quality. Try a few drops of lavender essential oil on your pillow, or drink lavender tea before bed.\n\nIt's like aromatherapy for your nervous system! Do you have any scents that help you feel calm? 🌸"
    },
    {
        "day_number": 38,
        "category": "sleep",
        "message": "Alcohol and sleep reality check! 🍷 While alcohol might make you feel sleepy initially, it actually disrupts your deep sleep and REM sleep later in the night.\n\nYou might fall asleep faster but wake up feeling less rested. If you drink, try to finish at least 3 hours before bed. How does alcohol affect your sleep quality? 🥂"
    },
    {
        "day_number": 39,
        "category": "sleep",
        "message": "The 20-minute rule! ⏱️ If you can't fall asleep within 20 minutes, get up and do a quiet, boring activity in dim light until you feel sleepy, then return to bed.\n\nLying awake frustrated trains your brain to associate bed with being awake. What do you usually do when you can't fall asleep? 📚"
    },
    {
        "day_number": 40,
        "category": "sleep",
        "message": "Sleep position matters! 🛌 Side sleeping is generally best for your spine and breathing, especially sleeping on your left side which can improve digestion and circulation.\n\nIf you're a stomach sleeper, try hugging a pillow to gradually train yourself to side sleep. What's your natural sleep position? 💤"
    },

    # DAYS 41-60: NUTRITION TIPS
    {
        "day_number": 41,
        "category": "nutrition",
        "message": "Timing is everything! 🍽️ Here's a metabolism hack that costs nothing: eat your biggest meal when you're naturally hungriest (for most people, that's lunch) and make dinner smaller.\n\nYour body processes food 15% better at midday than evening. It's like giving your metabolism a helping hand! When do you typically feel hungriest during the day? 🔥"
    },
    {
        "day_number": 42,
        "category": "nutrition",
        "message": "The thirst trap! 💧 Plot twist: that hunger you're feeling between meals might actually be thirst in disguise. Your brain's hunger and thirst signals can get crossed. Next time you feel snacky, drink a glass of water and wait 10 minutes.\n\nYou might be surprised! Have you ever noticed this hunger vs. thirst mix-up? 🤔"
    },
    {
        "day_number": 43,
        "category": "nutrition",
        "message": "The half-plate rule! 🥬 Super simple guideline: fill half your plate with vegetables at lunch and dinner. They're packed with nutrients, fiber, and water, so you'll feel satisfied with fewer calories.\n\nPlus, it naturally crowds out less healthy options without feeling restrictive. What are your go-to vegetables that you actually enjoy eating? 🌈"
    },
    {
        "day_number": 44,
        "category": "nutrition",
        "message": "Slow down and savor! 🧘‍♀️ Try putting your fork down between bites and really tasting your food. It takes about 20 minutes for your brain to register fullness, so eating slowly helps you recognize when you're actually satisfied.\n\nPlus, you might discover you enjoy your food more! Are you typically a fast eater or do you naturally eat slowly? ✨"
    },
    {
        "day_number": 45,
        "category": "nutrition",
        "message": "Fiber is your friend! 🌾 Aim for 25-35g daily from whole foods like beans, berries, oats, and veggies. Fiber keeps you full longer, feeds your good gut bacteria, and helps stabilize blood sugar.\n\nStart gradually if you're not used to it - your digestive system will thank you for the gentle introduction!What's your favorite high-fiber food? 🫘"
    },
    {
        "day_number": 46,
        "category": "nutrition",
        "message": "Fat fear is so outdated! 🥑 Your body needs healthy fats from sources like avocados, nuts, olive oil, and fatty fish. They help you absorb vitamins, keep you satisfied longer, and support brain function.\n\nThe real villain is highly processed foods, not natural fats! What's your favorite source of healthy fats? 🐟"
    },
    {
        "day_number": 47,
        "category": "nutrition",
        "message": "Prep day game-changer! 🥘 Spend 30 minutes this weekend washing and chopping vegetables or cooking some grains and proteins for the week.\n\nWhen healthy options are grab-and-go ready, you're way more likely to choose them when you're busy or tired. What's one thing you could prep today to make your week easier? 👩‍🍳"
    },
    {
        "day_number": 48,
        "category": "nutrition",
        "message": "Blood sugar balance magic! ⚖️ Pair carbs with protein or healthy fats to prevent energy crashes. Think apple slices with almond butter, oatmeal with Greek yogurt, or whole grain toast with avocado.\n\nThis combo slows sugar absorption and keeps your energy steady instead of spiking and crashing. What's your favorite balanced snack combo? 🍎"
    },
    {
        "day_number": 49,
        "category": "nutrition",
        "message": "Eat the rainbow! 🌈 Different colored fruits and vegetables provide different antioxidants and nutrients. Purple berries, orange carrots, dark leafy greens, red tomatoes - each color offers unique benefits.\n\nIt's like giving your body a full spectrum of protection and energy! What's the most colorful meal you've had recently? 🎨"
    },
    {
        "day_number": 50,
        "category": "nutrition",
        "message": "The 80/20 approach! 🎯 Aim to eat nutritiously about 80% of the time and allow flexibility for the other 20%. This keeps you sane, social, and sustainable long-term.\n\nPerfect eating isn't realistic or necessary - consistency beats perfection every single time! How do you balance healthy eating with actually enjoying life? 😊"
    },
    {
        "day_number": 51,
        "category": "nutrition",
        "message": "Protein power breakfast! 🍳 Starting your day with 20-30g of protein can reduce cravings throughout the day and keep your energy stable. Think eggs, Greek yogurt, protein smoothie, or even leftovers!\n\nYour body needs amino acids to function optimally all day long. What's your favorite protein-rich breakfast? 💪"
    },
    {
        "day_number": 52,
        "category": "nutrition",
        "message": "Mindful eating check-in! 🧘‍♀️ Before you eat, pause and ask: Am I actually hungry? What does my body need right now? Sometimes we eat out of boredom, stress, or habit rather than true hunger.\n\nThis simple awareness can transform your relationship with food! What triggers non-hunger eating for you? 💭"
    },
    {
        "day_number": 53,
        "category": "nutrition",
        "message": "Grocery shopping strategy! 🛒 Shop the perimeter of the store first - that's where the fresh, whole foods live. The center aisles are mostly processed foods.\n\nFill your cart with real foods that don't need ingredient lists, then venture into the middle for pantry staples. What's your grocery shopping strategy? 🥕"
    },
    {
        "day_number": 54,
        "category": "nutrition",
        "message": "Spice up your life! 🌶️ Herbs and spices aren't just flavor enhancers - they're packed with antioxidants and anti-inflammatory compounds.\n\nTurmeric, ginger, garlic, cinnamon, and fresh herbs can literally add medicine to your meals. What's your favorite spice or herb to cook with? 🧄"
    },
    {
        "day_number": 55,
        "category": "nutrition",
        "message": "Batch cooking brilliance! 🥘 Cook once, eat multiple times! Make a big batch of soup, chili, or grain bowls on Sunday and portion them out for easy meals all week.\n\nYour future hungry self will thank you for having real food ready to go! What's your go-to batch cooking recipe? 👩‍🍳"
    },
    {
        "day_number": 56,
        "category": "nutrition",
        "message": "Reading food labels! 🏷️ Look at the ingredient list, not just the nutrition facts. If you can't pronounce it or don't know what it is, your body probably doesn't either.\n\nChoose foods with short ingredient lists of real foods. What's the weirdest ingredient you've seen on a food label? 🤔"
    },
    {
        "day_number": 57,
        "category": "nutrition",
        "message": "Portion size reality check! 🥄 Use your hand as a portion guide: protein = palm size, carbs = cupped hand, fats = thumb size, vegetables = as much as you can fit in both hands.\n\nThis works for any size person and doesn't require measuring cups! Do you pay attention to portion sizes? ✋"
    },
    {
        "day_number": 58,
        "category": "nutrition",
        "message": "Seasonal eating! 🍂 Try to eat fruits and vegetables that are in season in your area. They're usually fresher, more nutritious, less expensive, and taste better.\n\nPlus, your body naturally craves different foods in different seasons for good reasons! What's your favorite seasonal food right now? 🍓"
    },
    {
        "day_number": 59,
        "category": "nutrition",
        "message": "Gut health matters! 🦠 Include fermented foods like yogurt, kefir, sauerkraut, kimchi, or kombucha in your diet. These foods feed your good gut bacteria, which affects everything from immunity to mood to digestion.\n\nYour gut is like your second brain! Do you eat any fermented foods regularly? 🥛"
    },
    {
        "day_number": 60,
        "category": "nutrition",
        "message": "Food as fuel and joy! 😊 Remember that food is both nourishment for your body AND one of life's great pleasures.\n\nYou don't have to choose between healthy and delicious - the best approach includes both! What's a healthy food that you genuinely love eating? 🥗"
    },

    # DAYS 61-80: STRESS MANAGEMENT TIPS
    {
        "day_number": 61,
        "category": "stress",
        "message": "Navy SEAL secret weapon! 🫁 When stress hits, try 'box breathing': breathe in for 4 counts, hold for 4, breathe out for 4, hold empty for 4. Repeat this 4 times.\n\nThis technique activates your calm nervous system and can lower stress hormones in under 2 minutes. It's like having a reset button you can use anywhere! What's your go-to when stress hits? 🧘‍♀️"
    },
    {
        "day_number": 62,
        "category": "stress",
        "message": "Two-minute meditation! ✨ You don't need an hour or perfect silence. Just focus on your breath for 2 minutes. When your mind wanders (and it will!), gently bring it back to breathing.\n\nThis tiny investment can reduce stress hormones and improve focus for hours. Even 2 minutes is enough to make a difference! Do you ever try mini-meditations during your day? 🌸"
    },
    {
        "day_number": 63,
        "category": "stress",
        "message": "Nature is medicine! 🌳 Step outside for just 5-10 minutes today, even if it's just sitting by a window with plants visible. Nature exposure literally reduces cortisol (your stress hormone) and blood pressure while boosting mood.\n\nIt's like taking a chill pill, but free and natural! How much time do you typically spend outdoors during your day? 🌿"
    },
    {
        "day_number": 64,
        "category": "stress",
        "message": "Progressive relaxation magic! 💆‍♀️ Starting with your toes, tense each muscle group for 5 seconds, then completely relax it. Work your way up through your whole body.\n\nThis helps release physical tension you might not even realize you're carrying. It's amazing how much stress lives in our muscles! Where do you tend to hold tension in your body? 🦶"
    },
    {
        "day_number": 65,
        "category": "stress",
        "message": "Gratitude as stress relief! 💚 When you're feeling overwhelmed, pause and name 3 things you're grateful for right now. This literally shifts your brain from stress mode to appreciation mode, changing your brain chemistry in real time.\n\nIt sounds too simple to work, but it's surprisingly powerful! What are you genuinely grateful for today? ✨"
    },
    {
        "day_number": 66,
        "category": "stress",
        "message": "Boundary bootcamp! 🛡️ Practice this phrase: 'Let me check my calendar and get back to you' instead of immediately saying yes to requests.\n\nThis tiny pause gives you time to consider your actual capacity and prevents overcommitting. Protecting your time is protecting your peace of mind! How comfortable are you with setting boundaries? 💭"
    },
    {
        "day_number": 67,
        "category": "stress",
        "message": "Move that stress! 🚶‍♀️ When you feel stressed, try gentle movement like stretching, walking around the block, or dancing to one favorite song. Physical movement helps your body process stress hormones and releases feel-good endorphins.\n\nYou don't need intense exercise - just get your body moving! What kind of movement feels good when you're stressed? 💃"
    },
    {
        "day_number": 68,
        "category": "stress",
        "message": "Digital detox break! 📱 Take a 15-30 minute break from all screens and notifications right now if you can. Read something, take a walk, do a puzzle, or just sit quietly.\n\nConstant information input increases stress more than we realize. Your brain deserves a break from the digital noise! How often do you take real breaks from technology? 🧩"
    },
    {
        "day_number": 69,
        "category": "stress",
        "message": "Scheduled worry time! ⏰ Set aside 15 minutes daily to write down your worries and brainstorm potential solutions. Having a designated 'worry time' helps prevent anxious thoughts from hijacking your entire day.\n\nYour brain feels heard and can let go more easily! Do you find that writing helps you process stressful thoughts? ✍️"
    },
    {
        "day_number": 70,
        "category": "stress",
        "message": "Connection cure! 💞 Reach out to someone you care about today - call, text, hug, or spend time together. Social connection is one of the most powerful stress reducers and mood boosters known to science.\n\nWe're literally wired for community! Who in your life always makes you feel better just by talking to them? 📞"
    },
    
    {
        "day_number": 71,
        "category": "stress",
        "message": "The 5-4-3-2-1 grounding technique! 🌍 When anxiety hits, name 5 things you can see, 4 things you can touch, 3 things you can hear, 2 things you can smell, and 1 thing you can taste.\n\nThis brings you back to the present moment and calms your nervous system instantly. It's like an emergency brake for anxiety! Have you tried grounding techniques before? 👁️"
    },
    {
        "day_number": 72,
        "category": "stress",
        "message": "Stress-busting shower ritual! 🚿 Turn your daily shower into a stress-relief session. As the water runs over you, imagine it washing away all the tension and worries from your day.\n\nFocus on the sensation of warmth and cleanliness. It's meditation disguised as hygiene! Do you have any daily rituals that help you reset? 🛁"
    },
    {
        "day_number": 73,
        "category": "stress",
        "message": "The power of 'No'! ❌ Practice saying no to small things throughout the day to build your boundary muscle. No to checking email during lunch, no to that extra meeting, no to staying up too late.\n\nEach small 'no' protects your energy for what really matters. What's one thing you could say no to today? 🛡️"
    },
    {
        "day_number": 74,
        "category": "stress",
        "message": "Stress and your jaw! 😬 Many people hold stress in their jaw without realizing it. Throughout the day, check if you're clenching and consciously relax your jaw muscles.\n\nGentle jaw massage or even chewing gum can help release this tension. Where does stress show up in your body? 💆‍♂️"
    },
    {
        "day_number": 75,
        "category": "stress",
        "message": "Laughter therapy! 😂 When was the last time you had a really good laugh? Laughter reduces stress hormones, boosts immune function, and releases endorphins.\n\nCall a funny friend, watch comedy, or just remember something hilarious. Sometimes the best medicine really is laughter! What always makes you laugh out loud? 🤣"
    },
    {
        "day_number": 76,
        "category": "stress",
        "message": "Stress and perfectionism! 🎯 Notice when you're setting impossible standards for yourself. 'Good enough' is often actually good enough, and perfectionism is just anxiety wearing a fancy outfit.\n\nPractice celebrating progress over perfection today. What's one area where you could ease up on yourself? 💚"
    },
    {
        "day_number": 77,
        "category": "stress",
        "message": "Aromatherapy on a budget! 🌸 Deep breathing alone is calming, but adding pleasant scents amplifies the effect. Try smelling fresh herbs from your garden, essential oils, or even just fresh air through an open window.\n\nYour sense of smell is directly connected to your emotional brain! What scents make you feel calm? 🌿"
    },
    {
        "day_number": 78,
        "category": "stress",
        "message": "The comparison trap! 📱 Social media can increase stress by making us compare our behind-the-scenes to everyone else's highlight reel.\n\nTry a social media break today, or at least unfollow accounts that make you feel bad about yourself. Your mental health is more important than likes! How does social media affect your stress levels? 💭"
    },
    {
        "day_number": 79,
        "category": "stress",
        "message": "Stress-eating awareness! 🍪 Notice if you reach for food when you're stressed rather than hungry. Stress eating is totally normal, but awareness helps you choose better coping strategies.\n\nTry drinking water, taking deep breaths, or calling a friend instead. What are your go-to stress relief strategies? 🥤"
    },
    {
        "day_number": 80,
        "category": "stress",
        "message": "Evening decompression ritual! 🌅 Create a simple routine that signals to your brain that the day is done. Maybe it's changing clothes, making tea, or writing three good things from your day.\n\nThis mental transition helps you leave work stress at work. What helps you transition from day mode to evening mode? ☕"
    },

    # DAYS 81-100: FITNESS TIPS
    {
        "day_number": 81,
        "category": "fitness",
        "message": "No gym required! 💪 Try this simple routine: 10 pushups (modify on knees if needed) when you wake up and 10 before bed. Morning pushups wake up your muscles and metabolism, evening ones help with overnight insulin sensitivity.\n\nYou'll notice feeling stronger within just one week! What's your favorite exercise that requires zero equipment? 🏋️‍♀️"
    },
    {
        "day_number": 82,
        "category": "fitness",
        "message": "The after-meal walk! 🚶‍♀️ Take a gentle 2-3 minute walk after eating, even if it's just around your home or office. This simple habit helps your muscles use glucose from your meal and can reduce blood sugar spikes by 30%.\n\nPlus it aids digestion and gives you a mental transition! Do you have any rituals after eating? 🍽️"
    },
    {
        "day_number": 83,
        "category": "fitness",
        "message": "Stair climbing power! 🪜 Choose stairs over elevators when you have the option, or just walk up and down the stairs at home a few extra times.\n\nIt's instant cardio that strengthens your legs and gets your heart pumping without any special equipment. Every single step counts toward better fitness! How many flights of stairs are part of your typical day? 📈"
    },
    {
        "day_number": 84,
        "category": "fitness",
        "message": "Desk warrior moves! 🧘‍♂️ Set a reminder to do simple stretches every hour: shoulder rolls, neck turns, reach toward the ceiling, and definitely stand up!\n\nSitting for long periods tightens everything and reduces circulation. These micro-movement breaks keep your body happy all day long. What's your longest stretch of sitting without moving? 💺"
    },
    {
        "day_number": 85,
        "category": "fitness",
        "message": "Kitchen dance party! 💃 Put on one favorite song and dance while cooking, cleaning, or just because. It's cardio, it's mood-boosting, and it's impossible to be stressed while dancing to music you love.\n\nPerfect moves are not required - just move your body and have fun! What song always makes you want to dance? 🎵"
    },
    {
        "day_number": 86,
        "category": "fitness",
        "message": "Balance challenge! 🦩 Practice standing on one foot while brushing your teeth, waiting in line, or during TV commercials. This simple balance work engages your core and improves stability.\n\nStart with 10-15 seconds and work up to 30 seconds on each foot. Your posture and coordination will thank you! How's your balance? 🎯"
    },
    {
        "day_number": 87,
        "category": "fitness",
        "message": "Exercise snacks! 💪 Do squats while your coffee brews, calf raises while brushing teeth, or wall pushups during commercial breaks.\n\nThese tiny 'exercise snacks' throughout the day add up to real fitness benefits without requiring a dedicated workout time. What daily activities could you pair with mini-exercises? ☕"
    },
    {
        "day_number": 88,
        "category": "fitness",
        "message": "Bedtime stretches! 🤸‍♀️ Spend 5 minutes before bed doing gentle stretches - reach for your toes, gentle spinal twists, stretch your arms overhead.\n\nThis helps your muscles recover from the day, improves circulation, and can even help you sleep better. Your body will feel less stiff tomorrow morning! Do you ever stretch before bed? 🌙"
    },
    {
        "day_number": 89,
        "category": "fitness",
        "message": "Walking meetings! 🚶‍♂️ For phone calls or casual 1-on-1 conversations, suggest walking while talking. You'll get movement in, breathe fresh air, and often have more creative, relaxed conversations.\n\nIt's especially perfect for catch-ups with friends or family calls! Have you ever tried a walking phone conversation? 📱"
    },
    {
        "day_number": 90,
        "category": "fitness",
        "message": "Rest is part of training! 😴 Your muscles actually grow and repair during rest periods, not during the workout itself. Make sure you're getting adequate sleep, staying hydrated, and listening to your body's signals for rest days.\n\nSometimes the best workout is no workout! How do you know when your body is asking for rest vs. when you're just feeling lazy? 💤"
    },
    {
        "day_number": 91,
        "category": "fitness",
        "message": "Functional fitness! 🎯 Focus on movements that help with daily life: squats (like sitting down and standing up), lunges (like climbing stairs), and pushes/pulls (like opening doors).\n\nThese movements train your body for real-world activities, not just gym performance. What daily activities could you turn into exercise? 🏠"
    },
    {
        "day_number": 92,
        "category": "fitness",
        "message": "Core strength everywhere! 💪 Your core isn't just abs - it includes all the muscles that stabilize your spine. Practice engaging your core while walking, standing in line, or even sitting at your desk.\n\nThink about gently pulling your belly button toward your spine. How often do you think about your core throughout the day? 🎯"
    },
    {
        "day_number": 93,
        "category": "fitness",
        "message": "Flexibility is freedom! 🤸‍♀️ Spend a few minutes daily stretching the areas that feel tight - usually hips, shoulders, and neck for most people.\n\nFlexibility isn't just for gymnasts; it's about being able to move freely through life without pain or restriction. What part of your body feels tightest right now? 🧘‍♀️"
    },
    {
        "day_number": 94,
        "category": "fitness",
        "message": "Playground workout! 🏞️ If you see a playground, use it! Monkey bars for upper body, slide stairs for cardio, benches for step-ups or pushups. Kids have the right idea about making movement fun and playful.\n\nWhen did you last play on playground equipment as an adult? 🐒"
    },
    {
        "day_number": 95,
        "category": "fitness",
        "message": "Consistency over intensity! 📅 Moving your body a little bit every day is better than one intense workout per week. Even 10 minutes daily builds the habit and keeps your body active.\n\nIt's about creating a lifestyle, not just checking a fitness box. What small movement could you commit to daily? 🚶‍♀️"
    },
    {
        "day_number": 96,
        "category": "fitness",
        "message": "Bodyweight strength! 💪 Your body is the best gym equipment you'll ever have. Master pushups, squats, lunges, and planks before worrying about fancy equipment.\n\nThese fundamental movements build real-world strength and can be done anywhere, anytime. Which bodyweight exercise challenges you the most? 🏋️‍♀️"
    },
    {
        "day_number": 97,
        "category": "fitness",
        "message": "Active commuting! 🚴‍♀️ Walk or bike part of your commute if possible, park farther away, or get off public transport one stop early. These small changes add movement to your day without requiring extra time for the gym.\n\nHow could you add more movement to your daily travel? 🚗"
    },
    {
        "day_number": 98,
        "category": "fitness",
        "message": "Listen to your body! 👂 Some days you'll feel energetic and strong, other days tired and achy. Adjust your movement accordingly - gentle stretching on low-energy days, more vigorous activity when you feel good.\n\nYour body gives you information; you just need to listen! How does your body communicate with you? 💭"
    },
    {
        "day_number": 99,
        "category": "fitness",
        "message": "Celebrate small wins! 🎉 Did you take the stairs today? That's worth celebrating! Walked for 10 minutes? Amazing!\n\nEvery bit of movement counts and deserves recognition. Building fitness is about accumulating small positive choices, not dramatic transformations. What movement victory can you celebrate today? 🌟"
    },
    {
        "day_number": 100,
        "category": "fitness",
        "message": "You made it to day 100! 🎊 Whether you've been following along with these tips or just started, the fact that you're here shows you care about your health. That's the first and most important step.\n\nFitness isn't about perfection - it's about showing up for yourself consistently. What's one health habit you're proud of developing? 💚"
    }
]


COLLECTION_NAME = "daily_health_tips"

async def seed_health_tips():
    db = await get_db_conn()
    collection = db[COLLECTION_NAME]

    # Clear existing tips if any
    await collection.delete_many({})

    # Insert all tips
    result = await collection.insert_many(rotatingHealthTips)
    logger.info(f"Inserted {len(result.inserted_ids)} health tips into '{COLLECTION_NAME}' collection.")


if __name__ == "__main__":
    asyncio.run(seed_health_tips())