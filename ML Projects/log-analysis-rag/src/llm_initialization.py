from dotenv import load_dotenv
import os
from config_reader import config
from logger_config import get_logger
from openai import OpenAI
import re

logger = get_logger(__name__)
_model=None

load_dotenv()
GROQ_API_KEY = os.getenv("Groq_API_KEY")
GROQ_MODEL=config.get("LLM MODEL","GROQ_MODEL",fallback="openai/gpt-oss-120b")
BASE_URL="https://api.groq.com/openai/v1"

def get_model(verbose=True):
    if verbose:
        logger.info("Inside get_model")
    global _model
    if _model is None:
        _model = OpenAI(
            base_url=BASE_URL,
            api_key=GROQ_API_KEY
        )
    if verbose:
        logger.info(f"model :{_model}")    
    return _model

def build_context(chunks,verbose=True):
    blocks=[]
    if verbose:
        logger.info(f"Inside build_context: length of chunks received: {len(chunks)}")
    for i,c in enumerate(chunks,start=1):
        header = f"[{i}] ----> {c['file_name']} lines::: startline: {c['start_line']}, endline: {c['end_line']}"
        if verbose:
            logger.info(f"i:: {i}, header:: {header}")
        blocks.append(f"{header}\n{c['text'].strip()}")
    result = "\n\n--\n\n".join(blocks)
    if verbose:
        logger.info(f"build_context::::result: {result}")                    
    return result

def build_citation(answer,chunks,verbose=True):
    if verbose:
        logger.info("Inside build_citation")
    '''Mappping the citations [1,2,...] found in the answers to it's original source'''
    used = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})
    if verbose:
        logger.info(f"used: {used}")    
    lines=[]
    for n in used:
        if 1 <= n <= len(chunks):
            c = chunks[n-1]
            lines.append(f"\** Citation: [{n}] {c['file_name']}, lines {c['start_line']}-{c['end_line']} **/")
    if verbose:
            logger.info(f"lines: {lines}")        
    return lines        


def generate_answer(question,chunks,verbose=True):
    if verbose:
        logger.info(f"Inside generate_answer: question: {question}")

    if not chunks:
        return "No relevant evidence found"

    system_prompt = (
    "You answer questions about log files using ONLY the evidence provided. Use the evidence you received and explain the response as if the you are an expert in that topic."
    "After each claim, cite the evidence number in square brackets, like [1] or [2][3]. "
    "Cite only numbers that appear in the evidence. "
    "If the evidence does not answer the question, say so. Do not guess."
)

    user_prompt = f"Evidence:\n{build_context(chunks=chunks)}\n\nQuestion: {question}"
    if verbose:
        logger.info(f"user prompt to LLM: {user_prompt}")

    llm_response = get_model().chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role":"system","content":system_prompt},
            {"role":"user","content":user_prompt}

        ],
    )
    answer =  llm_response.choices[0].message.content
    answer = answer.replace("【", "[").replace("】", "]")
    if verbose:
        logger.info(f"response from llm: {answer}")

    sources = build_citation(answer=answer,chunks=chunks)
    if not sources:
        return answer + "\n\n(No valid citations were found in this answer.)"
    return answer + "\n\nSources:\n" + "\n".join(sources) 

    
        

    
















