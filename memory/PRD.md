# AI Memory System - PRD

## Original Problem Statement
Build a full-stack AI memory system with visual execution tracing, similar to n8n, designed for developers to understand how AI memory works in real time.

## Architecture
- **Frontend**: React + React Flow (@xyflow/react) + Shadcn UI + Tailwind CSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB (chat history, execution traces) + Redis (memory metadata, scores)
- **AI**: OpenAI GPT-4o-mini via Emergent LLM key
- **Vector Store**: Simulated Pinecone (in-memory keyword similarity)

## User Personas
- AI/ML developers debugging memory systems
- Product engineers building personalization features
- Students learning about AI memory architectures

## Core Requirements
1. Chat interface with AI that builds memories over conversations
2. Visual execution pipeline (n8n-style) showing each step
3. Memory inspector with scores, toggle, delete, search
4. Live score simulator with weighted formula and threshold

## What's Been Implemented (Feb 2026)
- [x] Chat Interface with optimistic updates
- [x] 7-node execution pipeline visualization (User Input → Vector Retrieval → Relevance Scorer → Threshold Filter → LLM Response → Memory Extraction → Memory Storage)
- [x] Memory Inspector with score bars (relevance, recency, frequency, feedback)
- [x] Live Score Simulator with sliders and threshold (0.42)
- [x] Backend: POST /api/chat, GET /api/memories, DELETE/PATCH/POST memory CRUD
- [x] Backend: GET /api/execution/{id}, GET /api/chat/history
- [x] LLM-powered relevance scoring, memory extraction, personalized responses
- [x] Redis metadata storage with recency decay, frequency tracking
- [x] Animated React Flow pipeline with node data inspection
- [x] Dark mode, 3-column control room layout

## Prioritized Backlog
### P0 (Done)
- All core features implemented and tested

### P1
- WebSocket/SSE for real-time pipeline animation (currently post-hoc)
- Actual Pinecone integration for production vector search
- Session management UI (switch between sessions)

### P2
- Memory export/import
- Batch memory operations
- Custom scoring weights configuration
- Memory clustering visualization
- Conversation branching

## Next Tasks
1. Add real-time pipeline streaming via SSE
2. Implement session selector in chat panel
3. Add memory feedback UI (thumbs up/down per memory)
4. Consider Pinecone integration for production use
