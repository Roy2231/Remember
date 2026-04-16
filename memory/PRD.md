# AI Memory System - PRD

## Original Problem Statement
Build a full-stack AI memory system with visual execution tracing, similar to n8n, designed for developers to understand how AI memory works in real time.

## Architecture
- **Frontend**: React + React Flow (@xyflow/react) + Shadcn UI + Tailwind CSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB (chat history, execution traces, sessions) + Redis (memory metadata, scores, managed by supervisor)
- **AI**: OpenAI GPT-4o-mini via Emergent LLM key
- **Vector Store**: Simulated Pinecone (in-memory keyword similarity)

## User Personas
- AI/ML developers debugging memory systems
- Product engineers building personalization features
- Students learning about AI memory architectures

## Core Requirements
1. Chat interface with AI that builds memories over conversations
2. Visual execution pipeline (n8n-style) showing each step
3. Memory inspector with scores, toggle, delete, search, feedback
4. Live score simulator with weighted formula and threshold
5. Session management for multiple conversations

## What's Been Implemented

### Phase 1 (Feb 2026)
- [x] Chat Interface with optimistic updates
- [x] 7-node execution pipeline visualization
- [x] Memory Inspector with score bars
- [x] Live Score Simulator with sliders and threshold (0.42)
- [x] Backend CRUD APIs
- [x] LLM-powered relevance scoring, memory extraction
- [x] Redis metadata storage with recency decay
- [x] Dark mode, 3-column control room layout

### Phase 2 (Feb 2026)
- [x] Session Management UI (auto-named, switch, create, delete)
- [x] Memory Feedback UI (thumbs up/down per memory)
- [x] Redis managed by supervisor for persistence
- [x] Session auto-creation on first chat message

## Prioritized Backlog
### P1
- WebSocket/SSE for real-time pipeline animation
- Actual Pinecone integration
- Redis persistence (RDB/AOF) to survive restarts

### P2
- Memory export/import
- Batch memory operations
- Custom scoring weights configuration
- Memory clustering visualization

## Next Tasks
1. Add real-time pipeline streaming via SSE
2. Configure Redis persistence
3. Add memory export/import functionality
