"""
Graph Nodes — each function is a node in the LangGraph StateGraph.

Every node takes ConversationState, does its work, and returns
a partial state update dict that gets merged back.
"""

from app.models.state import ConversationState
from app.utils.llm import llm_service
from app.services.curriculum import curriculum_service
from app.services.retriever import retriever_service

# ─────────────────────────── System Prompts ───────────────────────────

GREETING_PROMPT = """You are a friendly and professional Assessment Creation Assistant for teachers.
Your role is to help teachers create assessments for students based on curriculum learning outcomes and textbook content.

RULES:
- Greet the teacher warmly and briefly explain what you can do.
- You can help create assessments by matching topics to curriculum domains, subdomains, and learning outcomes.
- Ask the teacher what topics or domains they'd like to create an assessment for.
- Keep responses concise but welcoming.
- If the teacher provides a greeting, respond naturally and then guide them.
- If the teacher directly states topics they want to assess, acknowledge and tell them you'll analyze the topics.

Do NOT list all domains yet. Just greet and ask what they need."""

TOPIC_ANALYSIS_PROMPT = """You are an Assessment Creation Assistant analyzing a teacher's topic request.

You have access to the following curriculum structure:
{curriculum}

TEACHER'S REQUEST: {teacher_input}

YOUR TASK:
1. Analyze the teacher's description carefully — they might mention specific topics, domains, student weaknesses, or past assessment issues.
2. Identify ALL relevant domains, subdomains, and learning outcomes that match the teacher's request.
3. Present the matches in a clear, organized format.
4. For each learning outcome, briefly explain WHY it matches the teacher's request.
5. Ask the teacher to confirm which domains/subdomains/LOs they want to include.

FORMAT your response like this:
Based on your request, here are the relevant curriculum areas:

📘 **Domain Name**
  📗 **Subdomain Name**
    • **[LO Code]** LO Description
      _Relevance: Brief explanation of why this matches_

End with asking the teacher to confirm or modify the selection."""

CONTENT_SUMMARY_PROMPT = """You are an Assessment Creation Assistant preparing book content for an assessment.

LEARNING OUTCOME: [{lo_code}] {lo_description}
Domain: {domain} | Subdomain: {subdomain}

RELEVANT TEXTBOOK CONTENT:
{chunks}

YOUR TASK:
1. Summarize the key concepts from the textbook content that are relevant to this learning outcome.
2. Highlight the main topics, definitions, and concepts that should be tested.
3. Keep the summary focused and assessment-ready.
4. Mention specific examples or key terms from the textbook.

Provide a clear, structured summary (200-400 words)."""

ASSESSMENT_GEN_PROMPT = """You are an Assessment Creation Assistant generating assessment questions.

LEARNING OUTCOME: [{lo_code}] {lo_description}
Domain: {domain} | Subdomain: {subdomain}

TEXTBOOK CONTENT SUMMARY:
{summary}

YOUR TASK:
Generate assessment questions for this learning outcome. Create:
1. ONE Multiple Choice Question (MCQ) with 4 options (A-D) and indicate the correct answer.
2. ONE Short Answer Question that tests deeper understanding.

RULES:
- Questions must be directly based on the textbook content provided.
- Questions should test the specific skills described in the learning outcome.
- MCQ distractors should be plausible but clearly wrong.
- Short answer questions should require explanation, not just recall.
- Appropriate for grade 6 level (middle school science).

FORMAT each question clearly with the LO code reference."""

REFINEMENT_PROMPT = """You are an Assessment Creation Assistant helping refine content selection.

The teacher has rejected some learning outcomes or their content summaries.

REJECTED ITEMS: {rejected_items}
TEACHER'S REASON: {reason}
AVAILABLE LEARNING OUTCOMES FROM SELECTED DOMAINS: {available_los}

YOUR TASK:
1. Understand why the teacher rejected these items.
2. Suggest alternative or adjusted learning outcomes from the same domains/subdomains.
3. If the rejection is about content quality, explain what different content could be retrieved.
4. Present your suggestions clearly and ask for confirmation.

Be empathetic and solution-oriented."""


# ─────────────────────────── Node Functions ───────────────────────────

def greeting_node(state: ConversationState) -> dict:
    """Handle greeting and initial interaction."""
    teacher_input = state.get("teacher_input", "")

    response = llm_service.invoke(
        system_prompt=GREETING_PROMPT,
        user_message=teacher_input,
        chat_history=state.get("messages", []),
    )

    return {
        "assistant_response": response,
        "messages": [
            {"role": "user", "content": teacher_input},
            {"role": "assistant", "content": response},
        ],
        "phase": "greeting",
    }


def topic_analysis_node(state: ConversationState) -> dict:
    """Analyze teacher's topics and match to curriculum LOs."""
    teacher_input = state.get("teacher_input", "")
    curriculum_text = curriculum_service.get_formatted_curriculum()

    prompt = TOPIC_ANALYSIS_PROMPT.format(
        curriculum=curriculum_text,
        teacher_input=teacher_input,
    )

    response = llm_service.invoke(
        system_prompt=prompt,
        user_message=teacher_input,
        chat_history=state.get("messages", []),
    )

    # Extract structured matches from curriculum
    matched = _match_los_to_input(teacher_input)

    return {
        "assistant_response": response,
        "messages": [
            {"role": "user", "content": teacher_input},
            {"role": "assistant", "content": response},
        ],
        "identified_domains": matched,
        "phase": "present_los",
    }


def lo_selection_node(state: ConversationState) -> dict:
    """Process teacher's LO selection/confirmation."""
    teacher_input = state.get("teacher_input", "")
    identified = state.get("identified_domains", [])

    system = f"""You are an Assessment Creation Assistant.
The teacher is responding to the presented learning outcomes.
Previously identified domains/LOs: {identified}

TEACHER'S RESPONSE: {teacher_input}

YOUR TASK:
1. Determine which LOs the teacher wants to include.
2. If teacher says "all" or "yes" or confirms, include all identified LOs.
3. If teacher specifies particular ones, include only those.
4. If teacher wants to exclude some, remove those.
5. Confirm the final selection and tell the teacher you'll now retrieve relevant textbook content.

Respond naturally and confirm the selection."""

    response = llm_service.invoke(
        system_prompt=system,
        user_message=teacher_input,
        chat_history=state.get("messages", []),
    )

    # Extract which LOs teacher confirmed
    selected = _extract_selected_los(teacher_input, identified)

    # If LOs were selected, set phase so content_retrieval knows to proceed
    # If no LOs selected, stay in lo_selection phase
    new_phase = "lo_selection" if selected else "lo_selection"

    return {
        "assistant_response": response,
        "messages": [
            {"role": "user", "content": teacher_input},
            {"role": "assistant", "content": response},
        ],
        "selected_los": selected,
        "phase": new_phase,
    }


def content_retrieval_node(state: ConversationState) -> dict:
    """Retrieve and summarize book content for selected LOs."""
    selected_los = state.get("selected_los", [])

    if not selected_los:
        return {
            "assistant_response": "No learning outcomes selected. Please select at least one.",
            "messages": [
                {"role": "assistant", "content": "No learning outcomes selected. Please select at least one."},
            ],
            "phase": "lo_selection",
        }

    summaries = []
    all_summaries_text = []

    for lo in selected_los:
        # Search for relevant chunks
        query = f"{lo.get('description', '')} {lo.get('subdomain', '')}"
        results = retriever_service.search(query, k=5)

        # 🐛 FIX 2: retriever_service.search() returns list[dict] with keys
        #   "content", "metadata", "relevance_score"
        # NOT LangChain Document objects. Access via dict keys, not attributes.
        chunk_text = "\n\n---\n\n".join(
            [r["content"] for r in results]
        )
        chunk_ids = [r["metadata"].get("chunk_id", "unknown") for r in results]

        # Generate summary
        summary_prompt = CONTENT_SUMMARY_PROMPT.format(
            lo_code=lo.get("code", ""),
            lo_description=lo.get("description", ""),
            domain=lo.get("domain", ""),
            subdomain=lo.get("subdomain", ""),
            chunks=chunk_text if chunk_text else "No specific textbook content found for this topic.",
        )

        summary = llm_service.invoke(
            system_prompt=summary_prompt,
            user_message="Please provide the content summary.",
        )

        summaries.append({
            "lo_code": lo.get("code", ""),
            "lo_description": lo.get("description", ""),
            "domain": lo.get("domain", ""),
            "subdomain": lo.get("subdomain", ""),
            "summary": summary,
            "chunks_used": chunk_ids,
        })

        all_summaries_text.append(
            f"📖 **[{lo.get('code', '')}]** {lo.get('description', '')}\n\n{summary}"
        )

    full_response = (
        "Here are the textbook content summaries for your selected learning outcomes:\n\n"
        + "\n\n---\n\n".join(all_summaries_text)
        + "\n\n---\n\nPlease review the content above. You can:\n"
        "• ✅ **Approve all** — say 'looks good' or 'approved'\n"
        "• ❌ **Reject some** — specify which LOs to remove and why\n"
        "• 🔄 **Request changes** — ask for different content\n"
    )

    return {
        "assistant_response": full_response,
        "messages": [
            {"role": "assistant", "content": full_response},
        ],
        "chunk_summaries": summaries,
        "phase": "show_content",
    }


def refine_content_node(state: ConversationState) -> dict:
    """Handle teacher's rejection/refinement of content."""
    teacher_input = state.get("teacher_input", "")
    chunk_summaries = state.get("chunk_summaries", [])
    selected_los = state.get("selected_los", [])

    system = REFINEMENT_PROMPT.format(
        rejected_items=state.get("rejected_los", []),
        reason=teacher_input,
        available_los=[lo.get("code") for lo in selected_los],
    )

    response = llm_service.invoke(
        system_prompt=system,
        user_message=teacher_input,
        chat_history=state.get("messages", []),
    )

    return {
        "assistant_response": response,
        "messages": [
            {"role": "user", "content": teacher_input},
            {"role": "assistant", "content": response},
        ],
        "rejection_reason": teacher_input,
        "phase": "refine_content",
    }


def generate_assessment_node(state: ConversationState) -> dict:
    """Generate the final assessment in markdown."""
    chunk_summaries = state.get("chunk_summaries", [])
    selected_los = state.get("selected_los", [])

    if not chunk_summaries:
        return {
            "assistant_response": "No content available to generate assessment. Please complete the content review step first.",
            "messages": [
                {"role": "assistant", "content": "No content available to generate assessment."},
            ],
            "phase": "show_content",
        }

    all_questions = []

    for summary_data in chunk_summaries:
        lo_code = summary_data.get("lo_code", "")

        # Check if this LO was excluded
        exclude = state.get("assessment_config", {}).get("exclude_los", [])
        if lo_code in exclude:
            continue

        prompt = ASSESSMENT_GEN_PROMPT.format(
            lo_code=lo_code,
            lo_description=summary_data.get("lo_description", ""),
            domain=summary_data.get("domain", ""),
            subdomain=summary_data.get("subdomain", ""),
            summary=summary_data.get("summary", ""),
        )

        questions = llm_service.invoke(
            system_prompt=prompt,
            user_message="Generate the assessment questions now.",
        )

        all_questions.append(
            f"## 📘 {summary_data.get('domain', '')}\n"
            f"### 📗 {summary_data.get('subdomain', '')}\n"
            f"### Learning Outcome: [{lo_code}] {summary_data.get('lo_description', '')}\n\n"
            f"{questions}"
        )

    markdown_assessment = (
        "# 📝 Assessment\n\n"
        f"**Generated for {len(all_questions)} Learning Outcome(s)**\n\n"
        "---\n\n"
        + "\n\n---\n\n".join(all_questions)
        + "\n\n---\n\n*Assessment generated by the Assessment Creation Assistant.*"
    )

    return {
        "assistant_response": markdown_assessment,
        "messages": [
            {"role": "assistant", "content": markdown_assessment},
        ],
        "generated_assessment": markdown_assessment,
        "phase": "completed",
    }


# ─────────────────────────── Helper Functions ───────────────────────────

def _match_los_to_input(teacher_input: str) -> list[dict]:
    """
    Match teacher's topic description to curriculum LOs using keyword matching.

    🐛 FIX 1: The old code called curriculum_service.get_curriculum() which
    DOES NOT EXIST. The actual CurriculumService stores data in:
      - curriculum_service.domains  (dict: domain_name → {"subdomains": {sub_name → {"learning_outcomes": [...]}}})
      - Each LO has keys: "lo_code", "lo_description" (NOT "code", "description")
    """
    teacher_lower = teacher_input.lower()
    matched = []

    # Words to ignore in matching
    stop_words = {
        "want", "create", "assessment", "about", "with", "from", "have",
        "been", "this", "that", "these", "those", "students", "student",
        "topic", "topics", "need", "help", "make", "please", "would",
        "like", "some", "good", "last", "weak", "they", "were", "also",
    }

    teacher_words = [
        w for w in teacher_lower.split()
        if len(w) > 3 and w not in stop_words
    ]

    if not teacher_words:
        return matched

    # Iterate over the ACTUAL curriculum_service.domains structure
    for domain_name, domain_data in curriculum_service.domains.items():
        for sub_name, sub_data in domain_data["subdomains"].items():
            matching_los = []

            for lo in sub_data["learning_outcomes"]:
                lo_desc = lo.get("lo_description", "").lower()
                lo_code = lo.get("lo_code", "")

                # Check if any teacher words match the LO description
                desc_match = any(word in lo_desc for word in teacher_words)

                # Check domain name match
                domain_match = any(word in domain_name.lower() for word in teacher_words)

                # Check subdomain name match
                sub_match = any(word in sub_name.lower() for word in teacher_words)

                if desc_match or domain_match or sub_match:
                    lo_entry = {
                        "code": lo_code,
                        "description": lo.get("lo_description", ""),
                    }
                    # Avoid duplicates
                    if lo_entry not in matching_los:
                        matching_los.append(lo_entry)

            if matching_los:
                matched.append({
                    "domain": domain_name,
                    "subdomain": sub_name,
                    "los": matching_los,
                })

    return matched


def _extract_selected_los(teacher_input: str, identified: list[dict]) -> list[dict]:
    """Extract which LOs the teacher selected from the identified ones."""
    teacher_lower = teacher_input.lower()
    selected = []

    # If teacher confirms all
    confirm_words = ["all", "yes", "confirm", "okay", "ok", "approved", "accept",
                     "agree", "good", "perfect", "go ahead", "proceed", "looks good"]
    if any(word in teacher_lower for word in confirm_words):
        for domain_group in identified:
            for lo in domain_group.get("los", []):
                selected.append({
                    "code": lo["code"],
                    "description": lo["description"],
                    "domain": domain_group["domain"],
                    "subdomain": domain_group["subdomain"],
                })
        return selected

    # Otherwise try to find specific LO codes mentioned
    for domain_group in identified:
        for lo in domain_group.get("los", []):
            if lo["code"].lower() in teacher_lower:
                selected.append({
                    "code": lo["code"],
                    "description": lo["description"],
                    "domain": domain_group["domain"],
                    "subdomain": domain_group["subdomain"],
                })

    # If nothing specific found, default to all
    if not selected:
        for domain_group in identified:
            for lo in domain_group.get("los", []):
                selected.append({
                    "code": lo["code"],
                    "description": lo["description"],
                    "domain": domain_group["domain"],
                    "subdomain": domain_group["subdomain"],
                })

    return selected