try:
    from langchain_community.memory.summary_buffer import ConversationSummaryBufferMemory as _Mem
    _USE_COMMUNITY = True
except ImportError:
    _USE_COMMUNITY = False

try:
    from langchain.memory import ConversationBufferMemory as _BufMem
    _USE_LANGCHAIN = True
except ImportError:
    _USE_LANGCHAIN = False


def get_memory():
    """Return a default memory instance for use in agent chains.

    Tries langchain_community first, then langchain, then returns None gracefully
    so the rest of the compiler still works without memory support installed.
    """
    if _USE_COMMUNITY:
        return _Mem(max_token_limit=2000, memory_key="history")
    if _USE_LANGCHAIN:
        return _BufMem(memory_key="history")
    return None
