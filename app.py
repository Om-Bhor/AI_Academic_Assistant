import streamlit as st
from main import answer

st.set_page_config(
    page_title="Campus Copilot",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Campus Copilot")

# Store chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant" and message.get("sources"):

            with st.expander("Sources"):

                for source in message["sources"]:
                    st.write(f"• {source}")

# Chat input
question = st.chat_input("Ask anything...")

if question:

    # Show user message
    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    # Generate answer
    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            response = answer(question)

        if isinstance(response, str):

            assistant_text = response
            sources = []

        else:

            assistant_text = response["answer"]
            sources = response.get("sources", [])

        st.markdown(assistant_text)

        if sources:

            with st.expander("Sources"):

                for source in sources:
                    st.write(f"• {source}")

    # Save assistant response
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": assistant_text,
            "sources": sources
        }
    )