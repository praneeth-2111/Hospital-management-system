from flask import Blueprint, jsonify, request
import mysql.connector
from config import DB_CONFIG


reports_bp = Blueprint("reports", __name__)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# =========================================================
# REPORTS DATA API
# =========================================================

@reports_bp.route("/api/reports-data", methods=["GET"])
def reports_data():

    connection = None
    cursor = None

    try:

        # -------------------------------------------------
        # DATE FILTER
        # -------------------------------------------------

        from_date = request.args.get("from")
        to_date = request.args.get("to")


        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)


        # =================================================
        # PATIENT FILTER
        # =================================================

        patient_filter = ""
        patient_params = []


        if from_date:

            patient_filter += """
                AND STR_TO_DATE(
                    AdmissionDate,
                    '%Y-%m-%d'
                ) >= %s
            """

            patient_params.append(from_date)


        if to_date:

            patient_filter += """
                AND STR_TO_DATE(
                    AdmissionDate,
                    '%Y-%m-%d'
                ) <= %s
            """

            patient_params.append(to_date)


        # =================================================
        # PATIENTS
        # =================================================

        cursor.execute(
            f"""
            SELECT COUNT(*) AS total
            FROM patients
            WHERE 1=1
            {patient_filter}
            """,
            patient_params
        )

        total_patients = cursor.fetchone()["total"]


        # =================================================
        # DOCTORS
        # =================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM doctors
        """)

        total_doctors = cursor.fetchone()["total"]


        # =================================================
        # NURSES
        # =================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM nurses
        """)

        total_nurses = cursor.fetchone()["total"]


        # =================================================
        # BEDS
        # =================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM beds
        """)

        total_beds = cursor.fetchone()["total"]


        # Available beds

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM beds
            WHERE Status = 'Empty'
        """)

        available_beds = cursor.fetchone()["total"]


        # Occupied beds

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM beds
            WHERE Status = 'Occupied'
        """)

        occupied_beds = cursor.fetchone()["total"]


        # Maintenance beds

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM beds
            WHERE Status = 'Maintenance'
        """)

        maintenance_beds = cursor.fetchone()["total"]


        # =================================================
        # PHARMACY
        # =================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pharmacy
        """)

        total_medicines = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COALESCE(SUM(Quantity), 0) AS total
            FROM pharmacy
        """)

        medicine_stock = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pharmacy
            WHERE Status = 'Low Stock'
        """)

        low_stock = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM pharmacy
            WHERE Status = 'Expired'
        """)

        expired_medicines = cursor.fetchone()["total"]


        # =================================================
        # MONTHLY PATIENTS
        # =================================================

        cursor.execute(
            f"""
            SELECT
                DATE_FORMAT(
                    STR_TO_DATE(
                        AdmissionDate,
                        '%Y-%m-%d'
                    ),
                    '%Y-%m'
                ) AS month,

                COUNT(*) AS total

            FROM patients

            WHERE AdmissionDate IS NOT NULL
              AND AdmissionDate != ''

              {patient_filter}

            GROUP BY month

            ORDER BY month
            """,
            patient_params
        )

        monthly_patients = cursor.fetchall()


        # =================================================
        # DISEASE DISTRIBUTION
        # =================================================

        cursor.execute(
            f"""
            SELECT
                Disease,
                COUNT(*) AS total

            FROM patients

            WHERE Disease IS NOT NULL
              AND Disease != ''

              {patient_filter}

            GROUP BY Disease

            ORDER BY total DESC

            LIMIT 10
            """,
            patient_params
        )

        disease_distribution = cursor.fetchall()


        # =================================================
        # RECENT ACTIVITIES
        # =================================================

        cursor.execute(
            f"""
            SELECT
                AdmissionDate,
                PatientName,
                PatientStatus

            FROM patients

            WHERE AdmissionDate IS NOT NULL
              AND AdmissionDate != ''

              {patient_filter}

            ORDER BY id DESC

            LIMIT 10
            """,
            patient_params
        )

        recent_activities = cursor.fetchall()


        # =================================================
        # RESPONSE
        # =================================================

        return jsonify({

            "success": True,

            "from_date": from_date,

            "to_date": to_date,

            "patients": total_patients,

            "doctors": total_doctors,

            "nurses": total_nurses,

            "beds": total_beds,

            "available_beds": available_beds,

            "occupied_beds": occupied_beds,

            "maintenance_beds": maintenance_beds,

            "total_medicines": total_medicines,

            "medicine_stock": medicine_stock,

            "low_stock": low_stock,

            "expired_medicines": expired_medicines,

            "monthly_patients": monthly_patients,

            "disease_distribution": disease_distribution,

            "recent_activities": recent_activities

        })


    # =====================================================
    # ERROR HANDLING
    # =====================================================

    except Exception as e:

        print("REPORTS ERROR:", e)

        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()