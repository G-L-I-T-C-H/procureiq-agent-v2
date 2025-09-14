#!/usr/bin/env python
import re
import sys
import warnings
import os
from datetime import datetime, timedelta

from crew import Procureiq as ResearchCrew

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

# Required RFQ fields
required_fields = ["what_to_acquire", "how_much", "deadline", "warranty"]
def get_validated_inputs():
    """
    Get and validate RFQ-related inputs from the user.
    """
    fields = {key: None for key in required_fields}

    def extract_fields(user_input):
        what = re.search(r"\b(computers?|laptops?|desktops?|printers?|monitors?|devices?|items?)\b", user_input, re.I)
        how_much = re.search(r"\b\d+\b", user_input)
        deadline = re.search(r"(week|month|day|deadline|by \w+ \d{1,2})", user_input, re.I)
        warranty = re.search(r"\b\d+[- ]?(year|month)[s]?\b", user_input, re.I)

        return {
            "what_to_acquire": what.group(0) if what else None,
            "how_much": how_much.group(0) if how_much else None,
            "deadline": deadline.group(0) if deadline else None,
            "warranty": warranty.group(0) if warranty else None,
        }

    user_input = input("Enter your RFQ request (e.g., 'I need 50 laptops with a 3-year warranty in 2 weeks'): ")
    extracted = extract_fields(user_input)
    fields.update(extracted)

    for key, value in fields.items():
        if value is None:
            prompt = f"Please specify {key.replace('_', ' ')}: "
            fields[key] = input(prompt)

    topic = (
        f"Initiate RFQ for {fields['how_much']} {fields['what_to_acquire']}. "
        f"Include standard business specs, {fields['warranty']} warranty, and target {fields['deadline']} delivery."
    )

    return topic, fields   # <-- return both


def run():
    """
    Run the crew with validated RFQ inputs.
    """
    topic, fields = get_validated_inputs()   # <-- unpack both
    today = datetime.now()
    two_weeks_from_now = today + timedelta(weeks=2)

    rfq_number = f"RFQ-{today.strftime('%Y%m%d')}-{str(today.microsecond)[-4:]}"
    issue_date = today.strftime("%Y-%m-%d")
    submission_deadline = two_weeks_from_now.strftime("%Y-%m-%d")

    inputs = {
        "topic": topic,
        "product_query": fields['what_to_acquire'],   # now works ✅
        "rfq_number": rfq_number,
        "issue_date": issue_date,
        "submission_deadline": submission_deadline,
        "issued_by": "SAP Labs India",
        "contact_person": "Sanjith.K",
        "email": "sanjithsap@sap.ac.in",
        "phone": "40989093874"
    }

    try:
        ResearchCrew().crew().kickoff(inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")



def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = {
        "topic": "AI-Driven Procurement Automation",
        'current_year': str(datetime.now().year)
    }
    try:
        ResearchCrew().crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        ResearchCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """
    Test the crew execution and return results.
    """
    inputs = {
        "topic": "RFx Automation",
        "current_year": str(datetime.now().year)
    }
    try:
        ResearchCrew().crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")


if __name__ == "__main__":
    run()
