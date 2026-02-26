import os
import asyncio
import boto3
from weasyprint import HTML
from tempfile import NamedTemporaryFile
import sys
from datetime import datetime
from pathlib import Path

try:

    from models.response import Response
    from logging_config import logger

except ImportError:
    project_root = Path().resolve()
    sys.path.append(str(project_root))
    from models.response import Response
    from logging_config import logger


os.environ['AWS_ACCESS_KEY_ID'] = 'AKIAUMJD7PI6FH7JCWTB'
os.environ['AWS_SECRET_ACCESS_KEY'] = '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'
os.environ['AWS_DEFAULT_REGION'] = 'eu-north-1'

AWS_S3_BUCKET = "aidndocs"

s3 = boto3.client("s3")


header = """
<head>
  <meta charset="UTF-8" />
  <title>Blood Test Report</title>
  <style>
      body {
      font-family: Arial, sans-serif;
      font-size: 12px;
    }
    ul {
      padding-left: 20px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 16px;
    }
    th, td {
      padding: 6px 10px;
      vertical-align: top;
    }
    th {
      background-color: #f5f5f5;
    }
    .priority-high {
      color: red;
      font-weight: bold;
    }
    .priority-medium {
      color: orange;
    }
    .section {
      margin-bottom: 10px;
    }
    @page {
      size: A4;
      margin: 2cm;
    }
  </style>
</head>
"""

async def generate_pdf(blood_report: dict, filename: str = "blood_report.pdf"):
    try:
        # Extract fields
        executive_summary = blood_report.get("executive_summary", "")
        already_optimal = blood_report.get("already_optimal", [])
        optimization_opportunities = blood_report.get("optimization_opportunities", [])
        biomarker_breakdown = blood_report.get("biomarker_breakdown", [])
        supplements = blood_report.get("supplements", [])
        foods = blood_report.get("foods", [])
        daily_habits = blood_report.get("daily_habits", [])
        meal_plan = blood_report.get("meal_plan", [])
        daily_tips = blood_report.get("daily_tips", [])
        next_steps = blood_report.get("next_steps", [])
        doctor_questions = blood_report.get("doctor_questions", [])
        disclaimer = blood_report.get("disclaimer", "")

        # Build HTML
        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        {header}
        <body>
        <h3 style='text-align: center;'>AIDN Blood Test Summary Report</h3>
        <div class="section">
            <b>Executive Summary</b>
            <p>{executive_summary}</p>
        </div>

        <div class="section">
            <b>Already Optimal</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in already_optimal)}
            </ul>
        </div>

        <div class="section">
            <b>Opportunities for Optimization</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in optimization_opportunities)}
            </ul>
        </div>

        <div class="section">
            <b>Biomarker Breakdown</b>
            <table>
                <thead>
                    <tr>
                        <th>Marker</th><th>Result</th><th>Unit</th>
                        <th>Clinical Range</th><th>Optimal Range</th>
                        <th>AIDN Insight</th><th>Meaning</th><th>Recommendation</th><th>Priority</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(f"<tr><td>{b['marker']}</td><td>{b['result']}</td><td>{b['unit']}</td><td>{b['clinical_range']}</td><td>{b['optimal_range']}</td><td>{b['assessment']}</td><td>{b['meaning']}</td><td>{b['recommendation']}</td><td class='priority-{b['priority'].lower()}'>{b['priority']}</td></tr>" for b in biomarker_breakdown)}
                </tbody>
            </table>
        </div>

        <div class="section">
            <b>Supplement Recommendations</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in supplements)}
            </ul>
        </div>

        <div class="section">
            <b>Recommended Foods</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in foods)}
            </ul>
        </div>

        <div class="section">
            <b>Daily Habits</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in daily_habits)}
            </ul>
        </div>

        <div class="section">
            <b>Sample Meal Plan</b>
            {''.join(f"<b>{m['time']} — {m['meal']}</b><ul>{''.join(f'<li>{i}</li>' for i in m['items'])}</ul><p><strong>Why:</strong> {m['rationale']}</p>" for m in meal_plan)}
        </div>

        <div class="section">
            <b>Daily Tips</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in daily_tips)}
            </ul>
        </div>

        <div class="section">
            <b>Next Steps</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in next_steps)}
            </ul>
        </div>

        <div class="section">
            <b>Questions to Ask Your Doctor</b>
            <ul>
                {''.join(f'<li>{item}</li>' for item in doctor_questions)}
            </ul>
        </div>

        <div class="section">
            <b>Disclaimer</b>
            <p>{disclaimer}</p>
        </div>
        </body>
        </html>
        """

        pdf_bytes = HTML(string=html).write_pdf()
        return Response(success=1, data={"pdf_bytes": pdf_bytes})
    except Exception as e:
        logger.error(f"Error while generating PDf: {e}")
        return Response(f"Error while generating PDf: {e}")


async def generate_pdf_and_upload(blood_report: dict, user_id: str) -> str:
    """
    Generate a blood report PDF, upload to S3 and return a one-time pre-signed URL.
    """
    # Extract fields
    executive_summary = blood_report.get("executive_summary", "")
    already_optimal = blood_report.get("already_optimal", [])
    optimization_opportunities = blood_report.get("optimization_opportunities", [])
    biomarker_breakdown = blood_report.get("biomarker_breakdown", [])
    supplements = blood_report.get("supplements", [])
    foods = blood_report.get("foods", [])
    daily_habits = blood_report.get("daily_habits", [])
    meal_plan = blood_report.get("meal_plan", [])
    daily_tips = blood_report.get("daily_tips", [])
    next_steps = blood_report.get("next_steps", [])
    doctor_questions = blood_report.get("doctor_questions", [])
    disclaimer = blood_report.get("disclaimer", "")

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    {header}
    <body>
    <h3 style='text-align: center;'>AIDN Blood Test Summary Report</h3>
    <div class="section">
        <b>Executive Summary</b>
        <p>{executive_summary}</p>
    </div>
    <div class="section">
        <b>Already Optimal</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in already_optimal)}
        </ul>
    </div>
    <div class="section">
        <b>Opportunities for Optimization</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in optimization_opportunities)}
        </ul>
    </div>
    <div class="section">
        <b>Biomarker Breakdown</b>
        <table>
            <thead>
                <tr>
                    <th>Marker</th><th>Result</th><th>Unit</th>
                    <th>Clinical Range</th><th>Optimal Range</th>
                    <th>AIDN Insight</th><th>Meaning</th><th>Recommendation</th><th>Priority</th>
                </tr>
            </thead>
            <tbody>
                {''.join(f"<tr><td>{b['marker']}</td><td>{b['result']}</td><td>{b['unit']}</td><td>{b['clinical_range']}</td><td>{b['optimal_range']}</td><td>{b['assessment']}</td><td>{b['meaning']}</td><td>{b['recommendation']}</td><td class='priority-{b['priority'].lower()}'>{b['priority']}</td></tr>" for b in biomarker_breakdown)}
            </tbody>
        </table>
    </div>
    <div class="section">
        <b>Supplement Recommendations</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in supplements)}
        </ul>
    </div>
    <div class="section">
        <b>Recommended Foods</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in foods)}
        </ul>
    </div>
    <div class="section">
        <b>Daily Habits</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in daily_habits)}
        </ul>
    </div>
    <div class="section">
        <b>Sample Meal Plan</b>
        {''.join(f"<b>{m['time']} — {m['meal']}</b><ul>{''.join(f'<li>{i}</li>' for i in m['items'])}</ul><p><strong>Why:</strong> {m['rationale']}</p>" for m in meal_plan)}
    </div>
    <div class="section">
        <b>Daily Tips</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in daily_tips)}
        </ul>
    </div>
    <div class="section">
        <b>Next Steps</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in next_steps)}
        </ul>
    </div>
    <div class="section">
        <b>Questions to Ask Your Doctor</b>
        <ul>
            {''.join(f'<li>{item}</li>' for item in doctor_questions)}
        </ul>
    </div>
    <div class="section">
        <b>Disclaimer</b>
        <p>{disclaimer}</p>
    </div>
    </body>
    </html>
    """

    # Generate PDF in temp file
    with NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_pdf:
        HTML(string=html).write_pdf(tmp_pdf.name)
        tmp_pdf_path = tmp_pdf.name
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    
    # S3 upload path
    s3_key = f"file/{user_id}_blood_reports/blood_report_{timestamp}.pdf"

    try:
        s3.upload_file(
            Filename=tmp_pdf_path,
            Bucket=AWS_S3_BUCKET,
            Key=s3_key,
            ExtraArgs={"ContentType": "application/pdf"}
        )

        # Generate a one-time public URL (valid for 120 mins)
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": AWS_S3_BUCKET, "Key": s3_key},
            ExpiresIn=7500
        )

        os.remove(tmp_pdf_path)
        return Response(success=1, data={"url": url})

    except Exception as e:
        os.remove(tmp_pdf_path)
        logger.error(f"❌ Failed to upload PDF to S3: {str(e)}")
        return Response(message=f"❌ Failed to upload PDF to S3: {str(e)}", data={"url": url})


async def upload_to_s3(pdf_bytes, user_id: str) -> str:
    """
    Generate a blood report PDF, upload to S3 and return a one-time pre-signed URL.
    """
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    
    # S3 upload path
    s3_key = f"file/{user_id}_blood_reports/blood_report_{timestamp}.pdf"

    # Write bytes to a temp file
    with NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_pdf:
        tmp_pdf.write(pdf_bytes)
        tmp_pdf.flush()  # Ensure all data is written
        tmp_pdf_path = tmp_pdf.name

    try:
        s3.upload_file(
            Filename=tmp_pdf_path,
            Bucket=AWS_S3_BUCKET,
            Key=s3_key,
            ExtraArgs={"ContentType": "application/pdf"}
        )

        # Generate a one-time public URL (valid for 120 mins)
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": AWS_S3_BUCKET, "Key": s3_key},
            ExpiresIn=7500
        )

        os.remove(tmp_pdf_path)
        return Response(success=1, data={"url": url})

    except Exception as e:
        os.remove(tmp_pdf_path)
        logger.error(f"Failed to upload PDF to S3: {str(e)}")
        return Response(message=f"Failed to upload PDF to S3: {str(e)}", data={"url": url})



if __name__ == "__main__":

    # Your JSON dict
    blood_report_data = {
        "executive_summary": "dummy summary",
        "already_optimal": [
            "Haemoglobin",
            "Red Blood Cells"
        ],
        "optimization_opportunities": [
            "Platelets count can be optimized for better blood health.",
            "White Blood Cell count could be reviewed for potential immune support."
        ],
        "biomarker_breakdown": [
            {
                "marker": "Haemoglobin",
                "result": "164.2",
                "unit": "g/L",
                "clinical_range": "135-180",
                "optimal_range": "140-160",
                "assessment": "Slightly above optimal range",
                "meaning": "Higher haemoglobin can be a sign of dehydration or high altitude adaptation.",
                "recommendation": "Ensure adequate hydration and monitor if consistently high.",
                "priority": "Medium"
            },
            {
                "marker": "Platelets",
                "result": "104.6",
                "unit": "10^9 cells/L",
                "clinical_range": "150-400",
                "optimal_range": "200-350",
                "assessment": "Below clinical range",
                "meaning": "Low platelets can affect blood clotting efficiency.",
                "recommendation": "Consider checking for any underlying conditions or discuss with provider.",
                "priority": "High"
            }
        ],
        "supplements": [
            "Vitamin C to support immune function: 500 mg daily",
            "Omega-3 fatty acids for cardiovascular support: 1000 mg daily"
        ],
        "foods": [
            "Leafy greens for platelet support",
            "Citrus fruits for vitamin C"
        ],
        "daily_habits": [
            "Stay hydrated with at least 2 liters of water per day",
            "Regular, moderate exercise to support blood flow and overall health"
        ],
        "meal_plan": [
            {
                "time": "Breakfast",
                "meal": "Omega-3 smoothie",
                "items": ["Spinach", "Chia seeds", "Almond milk", "Berries"],
                "rationale": "Rich in omega-3, fiber, and vitamins to kickstart the day"
            }
        ],
        "daily_tips": [
            "Aim to get 7-9 hours of quality sleep each night",
            "Practice stress management techniques like meditation or yoga"
        ],
        "next_steps": [
            "Consider a follow-up with a healthcare provider for low platelet levels",
            "Maintain a balanced diet rich in vitamins and minerals"
        ],
        "doctor_questions": [
            "What could be causing my low platelet count?",
            "Are there specific lifestyle changes I should adopt?"
        ],
        "disclaimer": "This report is for educational purposes only and is not a substitute for professional medical advice."
    }

    response = asyncio.run(generate_pdf_and_upload(blood_report_data, user_id="1232d22"))
    print(response)
