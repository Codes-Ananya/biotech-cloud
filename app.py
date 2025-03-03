from flask import Flask, request, jsonify, render_template
from db_util import get_connection
from uniprot_handler import fetch_uniprot_data
import psycopg2.extras  # Import DictCursor for PostgreSQL
import os

# Initialize Flask application
app = Flask(__name__)

# Define routes
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/search")
def search():
    return render_template("search.html")

@app.route("/search_suggestions")
def search_suggestions():
    query = request.args.get("query", "").strip()
    if len(query) < 3:
        return jsonify([])

    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT "entry", "protein_names" FROM proteome_data WHERE "entry" LIKE %s order by entry LIMIT 15', (f"{query}%",))
    results = cursor.fetchall()
    
    conn.close()
    return jsonify(results)

@app.route("/search_results", methods=["POST"])
def search_results():
    data = request.json
    query = data["query"]
    threshold = float(data["threshold"])
    limit_bound = data.get("limit_bound", False)

    print(f"Received Query: {query}, Threshold: {threshold}, Limit Bound: {limit_bound}")  # Debugging

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)  # Use DictCursor for PostgreSQL

    if limit_bound:
        sql_query = """
            SELECT p."pos" AS pos , p."res" AS res , p."iupred2" as iupred2
            FROM protein_data p
            JOIN proteome_parser pp
            ON p."protein" = pp."protein_name"
            WHERE p."protein" = %s AND p."iupred2" >= %s
              AND p."pos" BETWEEN pp."lower_bound" AND pp."upper_bound"
            ORDER BY p."pos"
        """
        print(f"Executing SQL with Limit Bound:\n{sql_query}")  # Debugging
        cursor.execute(sql_query, (query, threshold))
    else:
        sql_query = """
            SELECT "pos" AS pos , "res" AS res , "iupred2" as iupred2
            FROM protein_data
            WHERE "protein" = %s AND "iupred2" >= %s
        """
        print(f"Executing SQL without Limit Bound:\n{sql_query}")  # Debugging
        cursor.execute(sql_query, (query, threshold))

    protein_data = cursor.fetchall()

    print("Protein Data from DB:", protein_data)  # Debugging output in Flask console

    cursor.execute("""
        SELECT "lower_bound", "upper_bound"
        FROM proteome_parser
        WHERE "protein_name" = %s AND "parsed_value" = 'Amino Acid Position'
    """, (query,))
    transmembrane_data = cursor.fetchall()

    cursor.execute("""
        SELECT "lower_bound", "upper_bound"
        FROM proteome_parser
        WHERE "protein_name" = %s AND "parsed_value" = 'BINDING Amino Acid Position'
    """, (query,))
    binding_site_data = cursor.fetchall()

    conn.close()

    return jsonify({
        "protein_data": protein_data,
        "transmembrane_data": transmembrane_data,
        "binding_site_data": binding_site_data
    })

@app.route("/fetch_uniprot_entries", methods=["GET"])
def fetch_uniprot_entries():
    protein_id = request.args.get("protein_id")
    if not protein_id:
        return jsonify({"error": "Protein ID is required"}), 400

    result = fetch_uniprot_data(protein_id)
    return jsonify(result)

# Run the application
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))  # Default to 10000 for local testing
    app.run(host="0.0.0.0", port=port, debug=True)