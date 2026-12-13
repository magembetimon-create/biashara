"""Help / user-manual topic definitions for /help and print/PDF views."""


def _topics(lang0):
    if lang0:
        return {
            'enable-business': {
                'title': 'Kuwezesha akaunti na kusajiri biashara',
                'summary': 'Jinsi ya kuongeza akaunti ya biashara, kuichagua, na kuanza kuiendesha.',
                'note': 'Sehemu ya malipo/usajili wa mpango bado inaendelea kukamilishwa. Unaweza kusajiri na kuendesha biashara; baadhi ya hatua za malipo zinaweza kubadilika.',
                'tip': 'Baada ya kusajiri, hakikisha umechagua biashara sahihi kwenye Akaunti za Biashara kabla ya kufanya miamala.',
                'steps': [
                    'Ingia kwenye akaunti yako binafsi, kisha fungua <span class="hm-path">Settings → Akaunti za Biashara</span> au nenda <span class="hm-path">/busines_ac</span>.',
                    'Bonyeza <strong>Panua Akaunti</strong> / ongeza karakana. Unaweza pia kwenda <span class="hm-path">/stoku/AddStoku</span> au <span class="hm-path">/entpreg</span>.',
                    'Jaza jina la biashara, anwani (nchi hadi mtaa), na chaguo za matumizi/masoko kama zinavyoonekana.',
                    'Hifadhi. Biashara mpya itaonekana kwenye orodha ya akaunti.',
                    'Ikiwa unaona ujumbe <em>Akaunti haijawezeshwa</em>, chagua biashara hiyo na fuata maelekezo ya kuiwezesha (malipo yanaweza kuhitajika baadaye).',
                    'Bonyeza kadi ya biashara ili iwe akaunti unayoifanyia kazi sasa, kisha fungua Dashboard ya biashara.',
                ],
            },
            'register-items': {
                'title': 'Kusajiri bidhaa / huduma',
                'summary': 'Mpangilio wa kundi → aina → chapa → bidhaa baada ya kuwezesha biashara.',
                'tip': 'Anza na Kundi na Aina kabla ya kusajiri bidhaa nyingi ili kuepuka makosa ya uainishaji.',
                'steps': [
                    'Hakikisha akaunti ya biashara imechaguliwa na imewashwa.',
                    'Nenda <strong>Bidhaa → Paneli</strong> (<span class="hm-path">/stoku/bidhaapanel</span>).',
                    'Ongeza <strong>Kundi</strong>, kisha <strong>Aina</strong>, kisha <strong>Chapa</strong> (si lazima kila wakati).',
                    'Bonyeza <strong>Ongeza Bidhaa</strong> (<span class="hm-path">/stoku/ongezaBidhaa</span>) au tumia modal ya usajili.',
                    'Chagua Bidhaa au Huduma/Zana, andika jina, namna ya manunuzi/mauzo (jumla/rejareja), bei, na vipimo.',
                    'Hifadhi. Baadaye unaweza kuongeza rangi, size, na picha kwenye bidhaa husika.',
                ],
            },
            'business-profile': {
                'title': 'Muonekano wa wasifu wa biashara',
                'summary': 'Picha, logo, maelezo, na mawasiliano yanayoonekana kwa wateja.',
                'tip': 'Tumia picha yenye mwanga mzuri na logo safi; ukubwa mkubwa sana unaweza kukataliwa.',
                'steps': [
                    'Fungua <strong>Wasifu wa Biashara</strong> (<span class="hm-path">/biz_prof</span>).',
                    'Bonyeza <strong>Badili Picha</strong> kuweka bango/picha kuu ya biashara.',
                    'Pakia logo ndogo inayoonekana kwenye wasifu na risiti inapohitajika.',
                    'Andika maelezo/kauli mbiu na namba ya simu ya ofisi.',
                    'Ongeza taarifa za usajili wa biashara (mfano TIN) na hati ikiwa zinapatikana.',
                    'Hifadhi mabadiliko na hakiki muonekano kwenye dashboard / wasifu.',
                ],
            },
            'stock-adjust': {
                'title': 'Marekebisho ya stoku (kuongeza / kupunguza)',
                'summary': 'Jinsi ya kurekebisha idadi ya stoku bila mauzo au manunuzi ya kawaida.',
                'tip': 'Andika sababu ya marekebisho ili ripoti na ufuatiliaji wa mwenendo (Item Track) zieleweke.',
                'steps': [
                    'Nenda <strong>Stoku → Marekebisho stoku</strong> (<span class="hm-path">/stoku/reduceItemQuantity</span>).',
                    'Tafuta na chagua bidhaa unayotaka kurekebisha.',
                    'Weka idadi ya <strong>kuongeza</strong> au <strong>kupunguza</strong> kulingana na hali halisi.',
                    'Weka maelezo/sababu (mfano: hesabu tena, uharibifu, marekebisho).',
                    'Hifadhi. Angalia orodha ya marekebisho (<span class="hm-path">/stoku/AllAdjs</span>) kuthibitisha.',
                    'Unaweza pia kutumia <strong>Uhakiki Stoku</strong> (<span class="hm-path">/stoku/stockRecon</span>) kwa reconciliation ya mmiliki.',
                ],
            },
            'operations': {
                'title': 'Operesheni: uzalishaji, uhamisho na manunuzi',
                'summary': 'Shughuli za kila siku za stoku na manunuzi baada ya setup.',
                'tip': 'Kwa uhamisho kati ya matawi, hakikisha tawi lipokealo limethibitisha kupokea.',
                'steps': [
                    '<strong>Manunuzi:</strong> nenda <span class="hm-path">/purchase/newBill</span>, chagua msambazaji, chagua bidhaa kutoka autocomplete (si kuandika jina tu), weka qty, hifadhi.',
                    '<strong>Kuhamisha bidhaa:</strong> nenda <span class="hm-path">/stoku/kuhamisha</span>, chagua bidhaa na tawi lengwa, hifadhi. Fuatilia kwa <span class="hm-path">/stoku/transferNote</span> / receive.',
                    '<strong>Uzalishaji:</strong> fungua moduli ya Production (<span class="hm-path">/business/production/</span>), sajiri bidhaa zinazozalishwa na rekodi batch ya uzalishaji.',
                    'Baada ya kila operesheni, angalia stoku ya sasa au Item Movement Track kuthibitisha mwenendo.',
                    'Kwa mauzo, tumia invoice (<span class="hm-path">/mauzo/newInvoice</span>) au POS.',
                ],
            },
            'reports': {
                'title': 'Ripoti za jumla na nyingine',
                'summary': 'Jinsi ya kufungua ripoti, kuchuja kipindi, na kuhifadhi.',
                'tip': 'Anza na ripoti ya Mapato na Matumizi au General period report ili kupata picha ya haraka.',
                'steps': [
                    'Nenda <strong>Ripoti</strong> (<span class="hm-path">/riport/riportPage</span>).',
                    'Chagua aina: Mauzo, Manunuzi, Matumizi, Stock State, Income & Expenditure, n.k.',
                    'Weka tarehe ya kuanzia na hadi, kisha bonyeza kupata data.',
                    'Kwa ripoti ya kipindi/shift, tumia General period report au Stock Value Panel kutoka shift report.',
                    'Bonyeza mstari wowote (invoice/bill/bidhaa) kuona maelezo zaidi au mwenendo.',
                    'Unaweza kuhifadhi baadhi ya ripoti kwa jina ili kurudia baadaye.',
                ],
            },
            'quick-start': {
                'title': 'Mlolongo wa kuanza haraka',
                'summary': 'Hatua fupi kutoka akaunti hadi mauzo ya kwanza.',
                'steps': [
                    'Jisajili / Ingia → fungua Akaunti za Biashara.',
                    'Sajiri / wezesha biashara → weka wasifu (picha, logo, simu).',
                    'Ongeza Kundi → Aina → Bidhaa.',
                    'Ongeza akaunti ya fedha (<span class="hm-path">/akaunting/</span>) na msambazaji.',
                    'Rekodi manunuzi ya kwanza → fanya mauzo → angalia ripoti.',
                ],
            },
            'cost-overview': {
                'title': 'Mchanganuo wa gharama (maduka)',
                'summary': 'Bei ya usajili, usakinishaji/mafunzo, na vifaa vinavyoweza kuhitajika.',
                'tip': 'Usajili wa mwaka (Tsh 150,000) huokoa kuliko kulipa kila mwezi. Usakinishaji na mafunzo ni hiari — yanahitajika ikiwa unataka msaada wa kuingiza bidhaa na kuweka utaratibu wa kurekodi data.',
                'steps': [
                    'Soma jedwali la gharama hapa chini ili kupanga bajeti ya kuanza.',
                    'Chagua kifaa cha kufanyia kazi (laptop / POS / tablet) na printer inayokufaa.',
                    'Wasiliana nasi kwa usakinishaji, mafunzo, au oda ya vifaa: <strong>+255 753 202 965</strong> · service@fanyabiashara.com',
                ],
                'costs': [
                    {
                        'heading': 'Usajili (Subscription)',
                        'items': [
                            {'label': 'Mwaka 1', 'price': 'Tsh 150,000'},
                            {'label': 'Kwa mwezi', 'price': 'Tsh 15,000'},
                        ],
                    },
                    {
                        'heading': 'Usakinishaji, mafunzo na huduma',
                        'note': 'Hiari — ikiwa mwenye duka atahitaji usaidizi wa kuingiza bidhaa na kuweka utaratibu mzuri wa kutumia na kurekodi data. Bei inategemea ukubwa wa kazi.',
                        'items': [
                            {'label': 'Installation, training & servicing', 'price': 'Tsh 100,000 – 200,000'},
                        ],
                    },
                    {
                        'heading': 'Vifaa vya kufanyia kazi (chagua unavyohitaji)',
                        'note': 'Unaweza kuchagua kimoja au vyovyote vinavyofaa.',
                        'items': [
                            {'label': 'Laptop (touch screen)', 'price': 'Tsh 380,000'},
                            {'label': 'POS machine (touch screen desktop)', 'price': 'Tsh 1,200,000'},
                            {'label': 'Tablet', 'price': 'Kuanzia Tsh 100,000'},
                        ],
                    },
                    {
                        'heading': 'Printer (chagua moja au unavyohitaji)',
                        'items': [
                            {'label': 'Thermal printer 58mm', 'price': 'Tsh 150,000'},
                            {'label': 'Thermal printer 80mm', 'price': 'Tsh 300,000'},
                            {'label': 'Printer kubwa ya kawaida', 'price': 'Tsh 350,000'},
                        ],
                    },
                ],
            },
        }

    return {
        'enable-business': {
            'title': 'Enable account and register a business',
            'summary': 'How to add a business account, select it, and start operating.',
            'note': 'The payment / plan checkout section is still being completed. You can register and run a business; some payment steps may change.',
            'tip': 'After registering, select the correct business under Business Accounts before posting transactions.',
            'steps': [
                'From your personal account open <span class="hm-path">Settings → Business Accounts</span> or go to <span class="hm-path">/busines_ac</span>.',
                'Click <strong>Expand Account</strong> / add workshop. You can also use <span class="hm-path">/stoku/AddStoku</span> or <span class="hm-path">/entpreg</span>.',
                'Fill business name, address (country down to street), and usage/marketing options as shown.',
                'Save. The new business appears in your account list.',
                'If you see <em>Account not enabled</em>, open that card and follow enabling steps (payment may be required later).',
                'Click the business card to make it active, then open the business dashboard.',
            ],
        },
        'register-items': {
            'title': 'Register products / services',
            'summary': 'Group → category → brand → item setup after the business is enabled.',
            'tip': 'Create Groups and Categories first to keep the catalog clean.',
            'steps': [
                'Confirm the business account is selected and enabled.',
                'Go to <strong>Items → Panel</strong> (<span class="hm-path">/stoku/bidhaapanel</span>).',
                'Add a <strong>Group</strong>, then <strong>Category</strong>, then optional <strong>Brand</strong>.',
                'Open <strong>Add Item</strong> (<span class="hm-path">/stoku/ongezaBidhaa</span>) or the registration modal.',
                'Choose Product or Service/Tool, enter name, buy/sell mode, units, and prices.',
                'Save. Later add colors, sizes, and photos on the item.',
            ],
        },
        'business-profile': {
            'title': 'Business profile appearance',
            'summary': 'Banner, logo, description, and contact details customers see.',
            'tip': 'Use a clear photo and clean logo; oversized files may be rejected.',
            'steps': [
                'Open <strong>Business Profile</strong> (<span class="hm-path">/biz_prof</span>).',
                'Click <strong>Change Picture</strong> for the main banner/image.',
                'Upload a compact logo for profile and receipts where used.',
                'Add description/slogan and office phone number.',
                'Add registration details (e.g. TIN) and documents if available.',
                'Save and review how the profile looks on the dashboard.',
            ],
        },
        'stock-adjust': {
            'title': 'Stock adjustments (increase / decrease)',
            'summary': 'Correct stock quantities without a normal sale or purchase.',
            'tip': 'Always note the reason so Item Track and reports stay clear.',
            'steps': [
                'Go to <strong>Stock → Stock adjustment</strong> (<span class="hm-path">/stoku/reduceItemQuantity</span>).',
                'Search and select the item.',
                'Enter quantity to <strong>increase</strong> or <strong>decrease</strong>.',
                'Add a reason (recount, damage, correction).',
                'Save. Confirm under adjustments (<span class="hm-path">/stoku/AllAdjs</span>).',
                'Owners can also use <strong>Stock Reconciliation</strong> (<span class="hm-path">/stoku/stockRecon</span>).',
            ],
        },
        'operations': {
            'title': 'Operations: production, transfer, purchases',
            'summary': 'Day-to-day stock and purchasing after setup.',
            'tip': 'For branch transfers, confirm the destination branch received the stock.',
            'steps': [
                '<strong>Purchases:</strong> open <span class="hm-path">/purchase/newBill</span>, pick supplier, select items from autocomplete (not free-typed names only), set qty, save.',
                '<strong>Transfer:</strong> go to <span class="hm-path">/stoku/kuhamisha</span>, choose items and destination branch. Track via transfer/receive notes.',
                '<strong>Production:</strong> open Production (<span class="hm-path">/business/production/</span>), register produced items and record batches.',
                'After each operation, check current stock or Item Movement Track.',
                'For sales use invoice (<span class="hm-path">/mauzo/newInvoice</span>) or POS.',
            ],
        },
        'reports': {
            'title': 'General and other reports',
            'summary': 'Open reports, filter by period, and drill into details.',
            'tip': 'Start with Income & Expenditure or a general period report for a quick overview.',
            'steps': [
                'Open <strong>Reports</strong> (<span class="hm-path">/riport/riportPage</span>).',
                'Pick Sales, Purchases, Expenses, Stock State, Income & Expenditure, etc.',
                'Set from/to dates and load data.',
                'For shift/period stock, use General period report or Stock Value Panel from shift reports.',
                'Click a row (invoice/bill/item) for details or movement.',
                'Some reports can be saved by name for later.',
            ],
        },
        'quick-start': {
            'title': 'Quick-start checklist',
            'summary': 'Short path from account to first sale.',
            'steps': [
                'Register / Login → open Business Accounts.',
                'Register / enable business → set profile (photo, logo, phone).',
                'Add Group → Category → Items.',
                'Add a cash account (<span class="hm-path">/akaunting/</span>) and a supplier.',
                'Record first purchase → make a sale → open reports.',
            ],
        },
        'cost-overview': {
            'title': 'Cost overview (shops)',
            'summary': 'Subscription, setup/training, and optional hardware pricing.',
            'tip': 'A yearly subscription (Tsh 150,000) costs less than paying monthly. Installation & training are optional — useful if you need help loading products and setting up data-recording routines.',
            'steps': [
                'Review the cost table below to plan your startup budget.',
                'Pick a work device (laptop / POS / tablet) and a printer that fits your needs.',
                'Contact us for setup, training, or hardware orders: <strong>+255 753 202 965</strong> · service@fanyabiashara.com',
            ],
            'costs': [
                {
                    'heading': 'Subscription',
                    'items': [
                        {'label': '1 year', 'price': 'Tsh 150,000'},
                        {'label': 'Per month', 'price': 'Tsh 15,000'},
                    ],
                },
                {
                    'heading': 'Installation, training & servicing',
                    'note': 'Optional — if the shop owner needs help entering products and setting up a clear routine for using and recording data. Price depends on job size.',
                    'items': [
                        {'label': 'Installation, training & servicing', 'price': 'Tsh 100,000 – 200,000'},
                    ],
                },
                {
                    'heading': 'Work devices (choose what you need)',
                    'note': 'You can pick one or any combination that fits.',
                    'items': [
                        {'label': 'Laptop (touch screen)', 'price': 'Tsh 380,000'},
                        {'label': 'POS machine (touch screen desktop)', 'price': 'Tsh 1,200,000'},
                        {'label': 'Tablet', 'price': 'From Tsh 100,000'},
                    ],
                },
                {
                    'heading': 'Printer (choose one or as needed)',
                    'items': [
                        {'label': 'Thermal printer 58mm', 'price': 'Tsh 150,000'},
                        {'label': 'Thermal printer 80mm', 'price': 'Tsh 300,000'},
                        {'label': 'Standard large printer', 'price': 'Tsh 350,000'},
                    ],
                },
            ],
        },
    }


def get_topic(slug, lang0=True):
    topics = _topics(bool(lang0))
    return topics.get(slug)


def list_topics(lang0=True):
    order = [
        'quick-start',
        'cost-overview',
        'enable-business',
        'register-items',
        'business-profile',
        'stock-adjust',
        'operations',
        'reports',
    ]
    topics = _topics(bool(lang0))
    out = []
    for slug in order:
        t = topics.get(slug)
        if not t:
            continue
        out.append({
            'slug': slug,
            'title': t['title'],
            'summary': t.get('summary', ''),
            'note': t.get('note', ''),
            'tip': t.get('tip', ''),
            'steps': t.get('steps', []),
            'costs': t.get('costs') or [],
        })
    return out
