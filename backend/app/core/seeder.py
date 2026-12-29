"""
Startup seeder — inserts 3 sample documents (EN / RU / AR) if the
documents table is empty. Runs as a background asyncio task so it
does not delay server startup.
"""

import asyncio
import hashlib

from sqlalchemy import text as sa_text

from app.core.database import AsyncSessionLocal
from app.core.logging_config import logger
from app.models.document import Document
from app.utils.language_detect import detect_language

_EN_DOC = """\
Introduction to Retrieval-Augmented Generation (RAG)

Retrieval-Augmented Generation (RAG) is a technique that enhances large language models
(LLMs) by supplying them with relevant passages retrieved from an external knowledge base
before generating a response. Instead of relying solely on the parametric knowledge baked
into the model weights during training, RAG fetches up-to-date, domain-specific information
at inference time, dramatically reducing hallucinations and improving factual accuracy.

A typical RAG pipeline has three stages:

1. Indexing — Source documents (PDFs, DOCX, plain text) are split into overlapping chunks,
   converted into dense vector embeddings (e.g. BGE-M3 at 1024 dimensions), and stored in
   a vector database such as PostgreSQL with the pgvector extension.

2. Retrieval — When a user submits a query, the same embedding model converts the query
   into a vector. A hybrid search combines BM25 sparse scoring with cosine-similarity dense
   search; the two ranked lists are fused using Reciprocal Rank Fusion (RRF). A cross-encoder
   reranker (ms-marco-MiniLM-L-6-v2) then rescores the top candidates for maximum relevance.

3. Generation — The reranked passages are injected into the LLM prompt as context. The LLM
   (e.g. Qwen 2.5 7B via Ollama) synthesises a grounded, cited answer. Source attribution
   markers [1], [2] etc. link back to the retrieved chunks.

Key benefits of RAG over fine-tuning:
- No retraining required when the knowledge base changes.
- Responses are grounded in verifiable source documents.
- Works across languages — this system supports Arabic, English, and Russian.
- Latency is typically 1–3 seconds on consumer hardware.

RAG is now the dominant architecture for enterprise document assistants, legal research
tools, customer-support bots, and multilingual knowledge management systems.
"""

_RU_DOC = """\
Векторные базы данных и семантический поиск

Векторная база данных — это специализированная система хранения, предназначенная для
эффективного поиска высокоразмерных векторных представлений (эмбеддингов). В отличие от
традиционных реляционных СУБД, которые ищут точные совпадения по ключам, векторные базы
данных ищут приближённые ближайшие соседи (ANN — Approximate Nearest Neighbour) на основе
метрик сходства, таких как косинусное расстояние или евклидово расстояние.

Принцип работы

Нейронные сети-трансформеры, такие как BGE-M3, BERT или E5, преобразуют текст в плотные
векторы размерностью от 384 до 4096 измерений. Семантически похожие фрагменты текста
проецируются в близкие области векторного пространства. Это позволяет находить смысловые
совпадения даже при отсутствии общих ключевых слов.

Индексирование с помощью HNSW

Алгоритм HNSW (Hierarchical Navigable Small World) создаёт многоуровневый граф связей
между векторами. Каждый вектор соединяется с M ближайшими соседями. Поиск начинается с
верхнего уровня графа и постепенно спускается к нижнему, обеспечивая сублинейное время
запроса: O(log N) вместо O(N) при полном переборе.

Популярные решения: PostgreSQL + pgvector, Pinecone, Weaviate, Milvus, Qdrant.

Гибридный поиск

Только плотный поиск иногда упускает точные терминологические совпадения. Гибридный
подход сочетает разреженный поиск BM25 (аналог TF-IDF) с плотным векторным поиском,
а затем объединяет результаты с помощью алгоритма Reciprocal Rank Fusion (RRF). Это
повышает полноту при сохранении высокой точности.

Применение в RAG-системах: хранение чанков документов с их эмбеддингами, мгновенный
семантический поиск по запросу пользователя, а также поддержка многоязычных запросов
благодаря мультиязычным моделям эмбеддингов.
"""

_AR_DOC = """\
مقدمة إلى الذكاء الاصطناعي وتوليد المعزز بالاسترداد

الذكاء الاصطناعي (AI) هو مجال علوم الحاسوب الذي يسعى إلى بناء أنظمة قادرة على أداء
مهام تتطلب عادةً ذكاءً بشرياً، مثل الفهم والتفكير والتعلم واتخاذ القرارات. في العقد
الماضي، أحدثت نماذج اللغة الكبيرة (LLMs) ثورة في معالجة اللغة الطبيعية.

نماذج اللغة الكبيرة

تعتمد نماذج مثل GPT-4 وQwen وLLaMA على بنية المحوّل (Transformer) التي تُعالج
التسلسلات النصية من خلال آليات الانتباه الذاتي (Self-Attention). تُدرَّب هذه النماذج
على مليارات من النصوص لتتعلم العلاقات الإحصائية بين الكلمات والمفاهيم.

تقنية RAG (التوليد المعزز بالاسترداد)

تُعدّ تقنية RAG من أبرز التطورات في تطبيقات الذكاء الاصطناعي لعام 2024. تعمل هذه
التقنية على دمج قاعدة معرفة خارجية مع نموذج لغوي، مما يُمكّن النظام من:

- الإجابة على الأسئلة بناءً على وثائق محددة ومحدّثة.
- الاستشهاد بالمصادر الأصلية لدعم الإجابات [1] [2].
- دعم لغات متعددة بما فيها العربية والإنجليزية والروسية.
- تقليل الهلوسة (Hallucination) المرتبطة بالنماذج اللغوية.

تطبيقات عملية

تُستخدم أنظمة RAG على نطاق واسع في: المساعدين القانونيين، وأنظمة دعم العملاء، وبوابات
المعرفة المؤسسية، والمساعدين الطبيين، وخدمات الترجمة الذكية. تتميز هذه الأنظمة بقدرتها
على معالجة ملايين الوثائق وتقديم إجابات دقيقة في أقل من ثانيتين.

الاتجاهات المستقبلية

يتجه البحث نحو RAG متعدد الوسائط (نص + صور + جداول)، وRAG متعدد المراحل مع آليات
التحقق الذاتي، وتكامل أعمق مع قواعد البيانات الهيكلية (SQL) جنباً إلى جنب مع البيانات
غير الهيكلية.
"""

SAMPLE_DOCS = [
    ("en_rag_guide.txt", _EN_DOC),
    ("ru_vector_db.txt", _RU_DOC),
    ("ar_ai_intro.txt", _AR_DOC),
]


async def seed_sample_documents() -> None:
    """Idempotently seed the DB with 3 sample documents."""
    # Lazy import to avoid circular dependency at module load time
    from app.api.documents import ingest_document

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(sa_text("SELECT COUNT(*) FROM documents"))
            if (result.scalar() or 0) > 0:
                return  # already seeded

            logger.info("Seeding 3 sample documents (EN / RU / AR)…")
            for filename, content in SAMPLE_DOCS:
                content_hash = hashlib.sha256(content.encode()).hexdigest()
                lang = detect_language(content)
                doc = Document(
                    filename=filename,
                    language=lang,
                    content_hash=content_hash,
                )
                db.add(doc)
                await db.flush()
                doc_id = doc.id
                await db.commit()
                await ingest_document(doc_id, content)
                logger.info("Seeded %s (id=%d lang=%s)", filename, doc_id, lang)

            logger.info("Sample documents seeded successfully.")
        except Exception as exc:
            logger.error("Seeder failed: %s", exc)
