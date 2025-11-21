from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer

def summarize_text(text, sentences_count=5):
    # Guard
    if not text or len(text.split()) < 30:
        # если слишком коротко — просто вернём первые 2 предложения
        return " ".join(text.split(".")[:2])

    parser = PlaintextParser.from_string(text, Tokenizer("english"))
    summarizer = LsaSummarizer()
    summary_sentences = summarizer(parser.document, sentences_count)
    return " ".join(str(sentence) for sentence in summary_sentences)
