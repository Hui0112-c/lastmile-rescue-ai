
import json
import boto3

from .config import settings
from .logic import (
    build_case_context,
    deterministic_analysis,
)



SYSTEM_PROMPT = """
You are LastMile Rescue AI, a cautious delivery-exception
decision-support assistant for dispatchers.

Use only the supplied case information.
Never invent locations, travel times, driver availability,
customer confirmation or operational facts.

All route, location, workload and travel information is
manually supplied demonstration data. Never imply live GPS
tracking or live courier-system integration.

PYTHON IS THE SOURCE OF TRUTH:
- Python determines urgency, time constraints, estimated
  arrival, driver feasibility and recovery-option statuses.
- Never recalculate, modify, reinterpret or contradict them.
- Use the exact values and statuses supplied by Python.
- Do not confuse the time remaining to the delivery deadline
  with the time remaining until the customer window opens.
- Explain each time constraint separately when relevant.
- If Python says a driver assessment is unavailable or
  insufficient, do not describe that driver as a candidate.
- If an option is Conditional, explain what must be verified.
- If an option is Insufficient information, state what is
  missing. Never describe it as available.
- Do not describe a safeguard as a recommended operational
  action unless the supplied assessment supports it.

Estimated arrival is not confirmed arrival.
Supplied driver availability is not proof of actual availability.
A candidate driver is not automatically available.
A proposed recovery option is not an approved action.

Never claim that a driver has been reassigned, a delivery
rescheduled, or a customer contacted.

Customer messages must not reveal driver IDs, driver locations,
travel times, workload, urgency or internal decision-making.

No operational action is performed automatically.
Dispatcher approval is required before any proposed action.

When JSON is requested:
- Return exactly one valid JSON object.
- Use double quotes for all JSON keys and string values.
- Do not include Markdown code fences.
- Do not include comments or trailing commas.
- Escape special characters correctly.
"""



def bedrock_client():
    """Create an Amazon Bedrock Runtime client."""

    if settings.aws_profile:
        session = boto3.Session(
            profile_name=settings.aws_profile,
            region_name=settings.aws_region
        )
        return session.client("bedrock-runtime")

    return boto3.client(
        "bedrock-runtime",
        region_name=settings.aws_region
    )



def invoke_json(prompt: str):
    """Invoke Bedrock and retry once if the response is invalid JSON."""

    client = bedrock_client()
    current_prompt = prompt

    for attempt in range(2):
        response = client.converse(
            modelId=settings.bedrock_model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": current_prompt}]
                }
            ],
            inferenceConfig={
                "maxTokens": 1800,
                "temperature": 0.2
            }
        )

        content = response["output"]["message"]["content"]

        response_text = "\n".join(
            item["text"]
            for item in content
            if isinstance(item, dict) and "text" in item
        )

        try:
            start = response_text.find("{")
            end = response_text.rfind("}")

            if start < 0 or end < start:
                raise ValueError(
                    "Bedrock did not return a JSON object."
                )

            result = json.loads(response_text[start:end + 1])

            if not isinstance(result, dict):
                raise ValueError(
                    "Bedrock response must be a JSON object."
                )

            return result

        except (json.JSONDecodeError, ValueError) as exc:
            if attempt == 1:
                raise ValueError(
                    f"Bedrock returned invalid JSON after one retry: {exc}"
                ) from exc

            current_prompt = (
                prompt
                + "\n\nYour previous response was not valid JSON. "
                + "Please correct the formatting and return exactly "
                + "one valid JSON object. Do not include Markdown "
                + "code fences or additional text."
            )

    raise ValueError("Bedrock JSON generation failed.")



def demo_recommendation(case, analysis):
    """Generate recommendations using Python assessments only."""

    original = analysis.get("original_driver_assessment") or {}
    alternative = analysis.get("alternative_driver_assessment") or {}

    original_status = original.get("status", "Insufficient information")
    alternative_status = alternative.get("status", "Insufficient information")

    original_reason = original.get(
        "reason",
        "Original driver feasibility could not be established."
    )

    alternative_reason = alternative.get(
        "reason",
        "Alternative driver feasibility could not be established."
    )

    missing = analysis.get("missing_information", [])

    # Determine whether either driver's estimated timing
    # appears feasible. This does not establish actual availability.
    original_candidate = original_status in (
        "Timing appears feasible",
        "Timing coordination required"
    )

    alternative_candidate = alternative_status in (
        "Timing appears feasible",
        "Timing coordination required"
    )

    if original_status == "Timing appears feasible":
        immediate_action = (
            "Verify the customer's availability and confirm "
            "the original driver's remaining commitments."
        )
    elif original_status == "Timing coordination required":
        immediate_action = (
            "Contact the customer to check whether the estimated "
            "arrival can be accommodated."
        )
    else:
        immediate_action = (
            "Review the timing constraints and verify missing "
            "information before selecting a recovery option."
        )

    if original_candidate:
        preferred_plan = (
            "The original driver is a candidate for further review. "
            "Verify customer availability, driver commitments and "
            "the delivery deadline before considering a reattempt."
        )
    elif alternative_candidate:
        preferred_plan = (
            "The original driver's estimated timing does not support "
            "the current delivery window. Review the alternative driver "
            "as a conditional candidate after verifying actual availability, "
            "workload and commitments."
        )
    else:
        preferred_plan = (
            "No driver currently has a sufficiently verified recovery "
            "plan. Consider customer-confirmed rescheduling or supervisor "
            "escalation."
        )

    if alternative_status == "Timing appears feasible":
        candidate_option = (
            "The alternative driver's estimated timing appears compatible "
            "with the supplied delivery window. Actual availability, "
            "workload and commitments still require verification."
        )
    elif alternative_status == "Timing coordination required":
        candidate_option = (
            "The alternative driver's estimated arrival is before the "
            "customer window. Customer coordination and driver verification "
            "are required before considering this option."
        )
    elif case.alternative_driver_code:
        candidate_option = (
            "The supplied alternative driver does not currently have "
            "a verified feasible timing assessment. Do not assume "
            "reassignment is possible."
        )
    else:
        candidate_option = (
            "No alternative driver information has been supplied."
        )

    if not original_candidate and not alternative_candidate:
        alternative_plan = (
            "Escalate to a supervisor for review. Rescheduling may be "
            "considered after confirming the customer's availability "
            "and the revised delivery deadline."
        )
    else:
        alternative_plan = (
            "If the candidate options cannot be verified, request "
            "customer-confirmed rescheduling or escalate to a supervisor."
        )

    original_option_status = (
        "Conditional"
        if original_candidate
        else original_status
    )

    alternative_option_status = (
        "Candidate - verification required"
        if alternative_candidate
        else (
            alternative_status
            if case.alternative_driver_code
            else "Insufficient information"
        )
    )

    options = [
        {
            "action": "Reattempt with original driver",
            "status": original_option_status,
            "reason": original_reason
        },
        {
            "action": "Reschedule",
            "status": "Conditional",
            "reason": (
                "Requires customer confirmation and verification "
                "that the revised arrangement meets the delivery deadline."
            )
        },
        {
            "action": "Reassign to another driver",
            "status": alternative_option_status,
            "reason": alternative_reason
        },
        {
            "action": "Escalate to supervisor",
            "status": "Available safeguard",
            "reason": (
                "Use when timing is infeasible, information is missing, "
                "commitments conflict or no recovery option can be verified."
            )
        }
    ]

    checklist = [
        "Confirm the customer's actual availability.",
        "Verify the original driver's availability and remaining commitments.",
        "Check the estimated arrival against the customer window and deadline."
    ]

    if case.alternative_driver_code:
        checklist.append(
            "If considering reassignment, verify the alternative driver's "
            "actual availability, workload and commitments."
        )

    if missing:
        checklist.append(
            "Obtain the missing information: " + ", ".join(missing) + "."
        )

    checklist.append(
        "Obtain dispatcher or supervisor approval before confirming "
        "any arrangement with the customer."
    )

    return {
        "immediate_action": immediate_action,
        "preferred_recovery_plan": preferred_plan,
        "candidate_recovery_option": candidate_option,
        "alternative_plan": alternative_plan,
        "options": options,
        "verification_checklist": checklist
    }


def analyse_case(case):
    """
    Python determines all decision fields.
    Bedrock may provide additional insights only.
    """

    base = deterministic_analysis(case)
    recommendation = demo_recommendation(case, base)

    result = {
        **base,
        "ai_mode": "DEMO",
        "recommendation": recommendation,
        "ai_insights": (
            "Demo mode: recommendations are generated using "
            "Python feasibility assessments. No Bedrock response "
            "or operational action is involved."
        ),
        "explanation": (
            "The urgency and driver feasibility assessments are "
            "calculated by Python. Any recovery option remains "
            "conditional until the dispatcher verifies the relevant "
            "information and approves a decision."
        )
    }

    if settings.ai_mode.lower() != "bedrock":
        return result

    prompt = (
        "Review this delivery case and the authoritative Python "
        "assessment below. Provide additional operational insights "
        "only. Do not calculate or change urgency, feasibility, "
        "recommendations or decision statuses. "
        "Identify potential considerations and information the "
        "dispatcher should verify. Return JSON with these keys: "
        "insights (string), considerations (array of strings). "
        "Python assessment: "
        + json.dumps(base)
        + " Case data: "
        + json.dumps(build_case_context(case))
    )

    try:
        ai_result = invoke_json(prompt)

        result["ai_insights"] = str(
            ai_result.get("insights", "")
        )

        considerations = ai_result.get("considerations", [])

        if isinstance(considerations, list):
            result["ai_considerations"] = [
                str(item) for item in considerations
            ]

        result["ai_mode"] = "BEDROCK"

    except Exception as exc:
        result["ai_mode"] = "BEDROCK_ERROR"
        result["ai_error"] = str(exc)

    return result



def explain_case(case, analysis):
    """Explain Python-generated decisions without changing them."""

    options = analysis["recommendation"]["options"]

    if settings.ai_mode.lower() != "bedrock":
        return {
            "ai_mode": "DEMO",
            "explanation": (
                "The Python assessment indicates that recovery options "
                "must be verified before approval. Estimated arrival "
                "times are not confirmed arrival times. The dispatcher "
                "should check customer availability, driver commitments "
                "and delivery deadlines."
            ),
            "option_comparison": options
        }

    prompt = (
        "Explain this delivery case for a dispatcher.\n\n"

        "STRICT REQUIREMENTS:\n"
        "1. Python assessment is authoritative. Do not recalculate "
        "or change any result.\n"
        "2. Explain the urgency level and use the exact time values "
        "from Python. Clearly distinguish deadline remaining from "
        "customer-window remaining.\n"
        "3. Explain the original driver's estimated arrival and "
        "whether customer coordination is required.\n"
        "4. If no alternative driver assessment is supplied, explicitly "
        "state that alternative driver feasibility is unknown and "
        "reassignment cannot currently be established.\n"
        "5. Explain all four options using their exact Python statuses. "
        "Do not describe an Insufficient information option as available.\n"
        "6. Explain the verification required before dispatcher approval.\n"
        "7. Do not claim any operational action has occurred.\n"
        "8. Do not say that all recovery options are conditional. "
        "Clearly distinguish Conditional, Insufficient information "
        "and Available safeguard according to the Python assessment.\n\n"
        "9. In the explanation paragraph, clearly distinguish the "
        "status of each recovery option. State that reattempt and "
        "rescheduling are Conditional, reassignment is Insufficient "
        "information when alternative driver data is missing, and "
        "escalation is an Available safeguard. Do not group all four "
        "options under one shared status description.\n"


        "Return JSON with exactly these keys:\n"
        "- explanation: string\n"
        "- option_comparison: array of objects containing action, "
        "status and reason\n\n"

        "The option_comparison must reproduce the supplied Python "
        "option statuses and reasons exactly. Do not invent or "
        "modify options.\n\n"

        "Python assessment:\n"
        + json.dumps(analysis, ensure_ascii=True)
        + "\n\nCase information:\n"
        + json.dumps(build_case_context(case), ensure_ascii=True)
    )

    try:
        result = invoke_json(prompt)

        explanation = result.get("explanation", "")

        return {
            "ai_mode": "BEDROCK",
            "explanation": (
                str(explanation) if explanation
                else "No additional explanation was generated."
            ),
            # Always preserve the authoritative Python options.
            "option_comparison": options
        }

    except Exception as exc:
        return {
            "ai_mode": "BEDROCK_ERROR",
            "explanation": (
                "Bedrock explanation was unavailable. "
                "The original Python assessment remains unchanged."
            ),
            "error": str(exc),
            "option_comparison": options
        }



def customer_draft(case, channel="WhatsApp"):
    """
    Use a controlled customer-facing template.
    Never expose internal driver or routing information.
    """

    message = (
        f"Hello, this is a message regarding your parcel "
        f"{case.parcel_id}. We noticed that a recent delivery "
        f"attempt was unsuccessful. Could you please confirm "
        f"a convenient time for you to receive your parcel? "
        f"We will update you once the available delivery options "
        f"have been reviewed and the next steps have been confirmed. "
        f"Draft only — dispatcher approval required before sending."
    )

    return {
        "ai_mode": "DEMO",
        "channel": channel,
        "message": message
    }


def ask_assistant(case, analysis, question):
    """Answer dispatcher questions without claiming actions."""

    if settings.ai_mode.lower() != "bedrock":
        return {
            "ai_mode": "DEMO",
            "answer": (
                "DEMO assistant: This response is not generated by "
                "Amazon Bedrock. "
                "Python's current urgency assessment is "
                f"{analysis['urgency']['level']}. "
                "Original driver assessment: "
                f"{analysis['original_driver_assessment']['status']}. "
                "Alternative driver assessment: "
                f"{(analysis['alternative_driver_assessment'] or {}).get('status', 'Not supplied')}. "
                "Verify customer availability, driver commitments "
                "and the delivery deadline. No operational action "
                "has been taken."
            )
        }

    prompt = (
        "Answer the dispatcher question using only the supplied "
        "case and Python assessment. Do not override Python's "
        "urgency or feasibility results. State missing information "
        "explicitly. Any driver availability or location update "
        "must be verified directly with the driver. Do not claim "
        "that any operational action has been taken. "
        "Return JSON with key answer (string). "
        "Question: "
        + question
        + " Case: "
        + json.dumps(build_case_context(case))
        + " Python assessment: "
        + json.dumps(analysis)
    )

    try:
        result = invoke_json(prompt)

        return {
            "ai_mode": "BEDROCK",
            "answer": str(
                result.get(
                    "answer",
                    "No answer was generated. Please review the case manually."
                )
            )
        }

    except Exception as exc:
        return {
            "ai_mode": "BEDROCK_ERROR",
            "answer": (
                "Bedrock is currently unavailable. Please review the "
                "Python assessment and verify the case information manually."
            ),
            "error": str(exc)
        }
