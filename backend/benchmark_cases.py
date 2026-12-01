"""Simplified LoCoMo-style benchmark cases used by the evaluation dashboard."""

BENCHMARK_CASES = [
    {
        "id": "qa_basic_recall",
        "category": "question_answering",
        "name": "Basic Fact Recall",
        "setup_memories": ["User's name is Alice", "Alice works at Google as a senior engineer", "Alice prefers Python over JavaScript"],
        "query": "Where does Alice work?",
        "expected_keywords": ["Google"],
    },
    {
        "id": "qa_preference",
        "category": "question_answering",
        "name": "Preference Recall",
        "setup_memories": ["User loves hiking in mountains", "User dislikes cold weather", "User's favorite food is sushi"],
        "query": "What does the user enjoy doing outdoors?",
        "expected_keywords": ["hiking", "mountain"],
    },
    {
        "id": "retrieval_relevance",
        "category": "retrieval_quality",
        "name": "Relevant Memory Selection",
        "setup_memories": [
            "User is building a React dashboard",
            "User likes playing chess on weekends",
            "User needs help with TypeScript generics",
            "User enjoys cooking Italian food",
        ],
        "query": "Help me with my frontend project",
        "expected_memories": ["React dashboard", "TypeScript"],
        "noise_memories": ["chess", "cooking"],
    },
    {
        "id": "retrieval_threshold",
        "category": "retrieval_quality",
        "name": "Threshold Filtering",
        "setup_memories": [
            "User's project deadline is next Friday",
            "User bought a new guitar last month",
            "User needs to deploy to AWS",
        ],
        "query": "What are my work deadlines?",
        "expected_memories": ["deadline", "Friday"],
        "noise_memories": ["guitar"],
    },
    {
        "id": "multihop_combine",
        "category": "multi_hop_reasoning",
        "name": "Multi-Hop Inference",
        "setup_memories": [
            "User works at a startup called NexTech",
            "NexTech is building an AI-powered CRM",
            "User leads the backend team at NexTech",
        ],
        "query": "What is the user responsible for at their company?",
        "expected_keywords": ["backend", "AI", "CRM"],
    },
    {
        "id": "consistency_check",
        "category": "memory_consistency",
        "name": "Memory Consistency",
        "setup_memories": [
            "User moved from San Francisco to New York",
            "User currently lives in New York",
            "User's favorite restaurant is in Brooklyn",
        ],
        "query": "Where does the user live?",
        "expected_keywords": ["New York"],
        "contradicted_keywords": ["San Francisco"],
    },
]
