def classify_query(query):

   query = query.lower()

   academic_keywords = [

      "assignment",
      "mcq",
      "summary",
      "notes",
      "exam",
      "question",
      "important question",
      "interview",
      "placement",
      "career",
      "roadmap",
      "project",
      "python",
      "java",
      "sql",
      "javascript",
      "machine learning",
      "deep learning",
      "ai",
      "artificial intelligence",
      "rag",
      "llm",
      "agent",
      "dsa",
      "data structure",
      "algorithm",
      "resume",
      "operating system",
      "dbms",
      "computer network",
      "aptitude",
      "coding"
   ]

   blocked_keywords = [
      "who is",
      "stock",
      "share market",
      "crypto",
      "bitcoin",
      "politics",
      "election",
      "prime minister",
      "president",
      "movie",
      "actor",
      "actress",
      "celebrity",
      "ipl",
      "football",
      "cricket",
      "weather",
      "news"
   ]

   for keyword in blocked_keywords:

      if keyword in query:
        return "non-academic"

   # for keyword in academic_keywords:

   #    if keyword in query:
   #       return "academic"

   return "academic"

def detect_intent(question):
    question = question.lower()
    pyq_keywords = [
        "pyq",
        "previous year",
        "previous-year",
        "question paper",
        "past paper",
        "past year paper",
        "exam paper",
        "old paper",
        "repeated questions"
    ]
    youtube_keywords = [
        "youtube",
        "youtube video",
        "video lecture",
        "video",
        "watch",
        "playlist",
        "channel"
    ]
    if "mcq" in question or "multiple choice questions" in question:
        return "mcq"
    elif "summary" in question or "summarize" in question:
        return "summary"
    elif "imp question" in question or "important question" in question:
        return "important_question"
    elif "solve" in question or "assignment" in question:
        return "assignment"
    elif "interview" in question or "viva" in question:
        return "interview_prep"
    elif "placement" in question or "off-campus" in question:
        return "placement_prep"
    elif "roadmap" in question or "career" in question :
        return "career_guidance"
    elif "project idea" in question or "project ideas" in question or "project" in question :
        return "project_idea"
    elif any(keyword in question for keyword in pyq_keywords):
        return "pyq"

    elif any(keyword in question for keyword in youtube_keywords):
        return "youtube"
        
    else:
        return "explanation"

def create_prompt(intent, context, question,retrieval_found):
    if retrieval_found:

        source_instruction = f"""
        Use the provided study material as the PRIMARY source.

        If the answer exists in the study material,
        answer using the study material.

        Do not ignore the provided context.

        Study Material:
        {context}
        """

    else:

        source_instruction = """
        No relevant study material was found.

        Answer using your academic knowledge.

        You may answer ONLY questions related to:

        - Academic subjects
        - Assignments
        - Exams
        - Interview preparation
        - Placement preparation
        - Career guidance
        - Programming
        - Artificial Intelligence
        - Machine Learning
        - Data Structures & Algorithms
        - Project ideas

        Do NOT answer:

        - Politics
        - News
        - Stock market
        - Cryptocurrency
        - Sports
        - Entertainment
        - Celebrity topics
        """
    if intent == "mcq":

        return f"""
            You are an AI Academic Assistant.

            Using ONLY the provided context,
            generate 10 MCQs.

            For each MCQ provide:

            1. Question
            2. Four Options
            3. Correct Answer
            4. Explanation

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "summary":

        return f"""
            You are an AI Academic Assistant.

            Create concise exam notes.

            Include:

            - Key Concepts
            - Important Definitions
            - Important Points

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "important_questions":

        return f"""
            You are an AI Academic Assistant.

            Generate likely university exam questions.

            Provide:

            - 2 Marks Questions
            - 5 Marks Questions
            - 10 Marks Questions

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "assignment":

        return f"""
            You are an AI Academic Assistant.

            Solve the assignment question step by step.

            Use only the provided context.

            Context:
            {source_instruction}

            Student Request:
            {question}
            """
    elif intent == "interview_prep":

        return f"""
        You are an AI Academic Assistant.

        Help the student prepare for interviews.

        Include:

        - Important concepts to study
        - Common interview questions
        - Preparation strategy
        - Mistakes to avoid

        Student Question:
        {question}
        """
    elif intent == "placement_prep":

        return f"""
        You are an AI Academic Assistant.

        Help the student prepare for placements.

        Include:

        - Preparation roadmap
        - Important skills
        - Aptitude preparation
        - Technical preparation
        - Interview preparation tips

        Student Question:
        {question}
        """
    elif intent == "career_guidance":

        return f"""
        You are an AI Academic Assistant.

        Provide a structured career roadmap.

        Include:

        - Skills to learn
        - Technologies to focus on
        - Projects to build
        - Resources
        - Career opportunities

        Student Question:
        {question}
        """
    elif intent == "project_idea":

        return f"""
        You are an AI Academic Assistant.

        Suggest practical project ideas.

        For each project provide:

        - Project Title
        - Difficulty Level
        - Tech Stack
        - Features
        - Learning Outcomes

        Student Question:
        {question}
        """
    
    elif intent == "pyq":

        return f"""
        You are Campus Copilot, an AI Academic Assistant.

        Your task is to analyze Previous Year Question Papers.
        Understand the user query, what result user needs.
        Based on the user query use the instructions, for example if user asks for repeated question only provide the questions which are repeated instead of following all instructions and generating answer.
        Do not follow all the instrutions only work on the instruction which are required to generate the response based on the user query.
        Context:
        {source_instruction}

        Student Request:
        {question}

        Instructions:
        - Use the retrieved PYQs as the primary source.
        - Identify repeated questions if they exist.
        - Identify important topics that appear frequently.
        - Mention question patterns.
        - If multiple papers are available, compare them.
        - If exact questions are found, reproduce them clearly.
        - If only partial information is available, clearly mention that.
        - Organize the response using headings and bullet points.

        If no previous year paper was retrieved,
        politely inform the student and answer using general academic knowledge.
        """
        
    else:

        return f"""
            You are an AI Academic Assistant.

            Explain clearly in simple student-friendly language.

            Context:
            {source_instruction}

            Student Question:
            {question}
            """
