import yake

def extract_keywords(text, top_k=10):
    if not text:
        return []
    kw = yake.KeywordExtractor(lan="en", top=top_k)
    keywords = kw.extract_keywords(text)
    return [word for word, score in keywords]
