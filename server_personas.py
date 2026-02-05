from flask import Flask, jsonify
import random
app = Flask(__name__)

# Lista de nombres para demostración
names = ['Juan', 'María', 'Pedro', 'Ana', 'Luis', 'Marta', 'Carlos', 'Isabel']
def get_random_name():
    return random.choice(names)
@app.route('/api/persona/<int:n>', methods=['GET'])
def get_personas(n):
    if n <= 0:
        return jsonify({'error': 'El número debe ser mayor que cero'}), 400
    personas = [get_random_name() for _ in range(n)]
    return jsonify(personas)
if __name__ == '__main__':
    app.run(debug=True)