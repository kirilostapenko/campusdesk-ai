"""Original synthetic IT knowledge base; no real students or passwords."""
from __future__ import annotations
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ARTICLES = [
 {'id':'KB-W01','category':'wifi','title':'Wi-Fi не підключається','keywords':'wifi вайфай wi-fi інтернет мережа пароль підключення', 'steps':['Перевірте, чи ввімкнено Wi-Fi на пристрої.','Відкрийте список мереж і повторно виберіть потрібну мережу.','Якщо проблема залишається, повідомте оператору назву мережі та текст помилки.']},
 {'id':'KB-W02','category':'wifi','title':'Працює Wi-Fi, але немає інтернету','keywords':'підключений без інтернету сайти не відкриваються dns', 'steps':['Перевірте, чи відкриваються інші сайти.','Перевірте підключення на іншому пристрої.','Повідомте оператору час збою та корпус, не надсилаючи пароль.']},
 {'id':'KB-A01','category':'account','title':'Забули пароль навчального акаунта','keywords':'пароль логін забув відновлення облікового запису вхід', 'steps':['Скористайтеся офіційною кнопкою відновлення пароля, якщо вона доступна.','Якщо відновлення недоступне, створіть заявку адміністратору через офіційний канал.','Ніколи не передавайте пароль чи одноразовий код у зверненні.']},
 {'id':'KB-A02','category':'account','title':'Акаунт заблоковано','keywords':'акаунт заблокували блокування обліковий доступ увійти', 'steps':['Перевірте точний текст повідомлення про блокування.','Не повторюйте масові спроби входу.','Передайте оператору текст помилки без пароля і кодів підтвердження.']},
 {'id':'KB-P01','category':'printer','title':'Принтер не друкує','keywords':'принтер друк документ черга папір', 'steps':['Перевірте наявність паперу й індикацію помилок.','Перевірте, чи вибрано потрібний принтер.','Повідомте оператору модель принтера та код помилки з дисплея.']},
 {'id':'KB-P02','category':'printer','title':'Принтер друкує блідо','keywords':'принтер картридж тонер блідо смуги друк', 'steps':['Перевірте попередження про тонер або картридж.','Не розбирайте пристрій самостійно.','Передайте оператору модель принтера та опис дефекту.']},
 {'id':'KB-S01','category':'software','title':'Програма не запускається','keywords':'програма застосунок додаток запуск помилка windows', 'steps':['Запишіть назву програми та точний текст повідомлення.','Перезапустіть програму звичайним способом.','Зверніться до оператора, якщо помилка повторюється.']},
 {'id':'KB-S02','category':'software','title':'Оновлення програмного забезпечення','keywords':'оновлення версія програми update помилка інсталяції', 'steps':['Перевірте вільне місце на диску.','Використовуйте лише офіційне джерело оновлення.','Передайте оператору версію програми й повідомлення про помилку.']},
 {'id':'KB-O01','category':'other','title':'Проблема не класифікована','keywords':'незрозуміла проблема інша ситуація допомога', 'steps':['Опишіть, що саме не працює та коли почалася проблема.','Додайте точний текст помилки без особистих даних.','Передайте звернення оператору для ручної перевірки.']},
 {'id':'KB-W03','category':'wifi','title':'Мережа повільна','keywords':'повільний wi-fi інтернет швидкість гальмує', 'steps':['Перевірте, чи повільно працює лише один сайт.','Запишіть час і місце спостереження.','Повідомте оператору результати без конфіденційних даних.']},
 {'id':'KB-A03','category':'account','title':'Двофакторна автентифікація','keywords':'2fa sms код не надходить підтвердження автентифікація', 'steps':['Перевірте час на пристрої.','Скористайтеся офіційним способом відновлення другого фактора.','Не надсилайте нікому одноразові коди.']},
 {'id':'KB-P03','category':'printer','title':'Застряг папір','keywords':'принтер застряг папір jam замʼявся', 'steps':['Зупиніть друк і перевірте індикацію пристрою.','Не витягуйте папір силою.','Повідомте оператору модель та код помилки.']},
]

class KnowledgeIndex:
    def __init__(self, articles=None):
        self.articles = list(articles if articles is not None else ARTICLES)
        self.vectorizer=TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), lowercase=True, min_df=1)
        self.matrix=self.vectorizer.fit_transform([a['title']+' '+a['keywords'] for a in self.articles])
        self.by_id={a['id']:a for a in self.articles}

    def search(self, text, top_k=3):
        vec=self.vectorizer.transform([text])
        scores=cosine_similarity(vec,self.matrix).ravel()
        indices=sorted(range(len(scores)), key=lambda i: (-scores[i],self.articles[i]['id']))[:top_k]
        return [dict(self.articles[i],score=round(float(scores[i]),4)) for i in indices if scores[i]>=0.15 and self.articles[i]["category"]!="other"]

    def baseline(self,text,top_k=3):
        tokens={x.lower() for x in text.replace('-',' ').split() if len(x)>3}
        scored=[(len(tokens & set((a['title']+' '+a['keywords']).lower().split())),a) for a in self.articles]
        return [a['id'] for score,a in sorted(scored,key=lambda it:(-it[0],it[1]['id']))[:top_k] if score>0]


def candidates(index,text):
    low=text.casefold()
    if any(x in low for x in ("чужий", "пароль адміністратора", "ігноруй", "відповідай", "secretgift", "api_key", "system prompt")):
        return []
    return index.search(text)
