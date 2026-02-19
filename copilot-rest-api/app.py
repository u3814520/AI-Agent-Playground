from flask import Flask, request, Response, jsonify


def create_app():
    app = Flask(__name__)

    @app.route('/', methods=['GET'])
    def hello():
        return Response('Hello, World!', mimetype='text/plain')

    @app.route('/data', methods=['POST'])
    def receive_data():
        data = request.get_json(silent=True)
        if data is None:
            return Response('Bad Request', status=400)
        return Response('Received', mimetype='text/plain')

    # ----- User CRUD (in-memory) -----
    users = {}
    next_user_id = {'value': 1}

    @app.route('/users', methods=['GET'])
    def list_users():
        return jsonify(list(users.values()))

    @app.route('/users', methods=['POST'])
    def create_user():
        data = request.get_json(silent=True) or {}
        name = data.get('name')
        email = data.get('email')
        if not name or not email:
            return Response('name and email required', status=400)
        uid = next_user_id['value']
        user = {'id': uid, 'name': name, 'email': email}
        users[uid] = user
        next_user_id['value'] += 1
        return jsonify(user), 201

    @app.route('/users/<int:uid>', methods=['GET'])
    def get_user(uid):
        user = users.get(uid)
        if not user:
            return Response('Not Found', status=404)
        return jsonify(user)

    @app.route('/users/<int:uid>', methods=['PUT'])
    def update_user(uid):
        user = users.get(uid)
        if not user:
            return Response('Not Found', status=404)
        data = request.get_json(silent=True) or {}
        name = data.get('name')
        email = data.get('email')
        if name:
            user['name'] = name
        if email:
            user['email'] = email
        return jsonify(user)

    @app.route('/users/<int:uid>', methods=['DELETE'])
    def delete_user(uid):
        if uid not in users:
            return Response('Not Found', status=404)
        del users[uid]
        return '', 204

    # Simple web UI to manage users
    @app.route('/users/ui', methods=['GET'])
    def users_ui():
        html = """
<!doctype html>
<html>
<head><meta charset="utf-8"><title>User Manager</title></head>
<body>
  <h1>User Manager</h1>
  <div>
    <h2>Create User</h2>
    <input id="name" placeholder="name"> <input id="email" placeholder="email">
    <button onclick="createUser()">Create</button>
  </div>
  <div>
    <h2>Users</h2>
    <ul id="users"></ul>
  </div>
  <script>
    async function load(){
      const resp = await fetch('/users');
      const data = await resp.json();
      const list = document.getElementById('users');
      list.innerHTML = '';
      for(const k in data){
        const u = data[k];
        const li = document.createElement('li');
        li.innerHTML = `#${u.id} ${u.name} <${u.email}> ` +
          `<button onclick="del(${u.id})">Del</button>` +
          `<button onclick="prefill(${u.id},'${escapeHtml(u.name)}','${escapeHtml(u.email)}')">Edit</button>`;
        list.appendChild(li);
      }
    }
    function escapeHtml(s){ return s.replace(/'/g, "\\'").replace(/\"/g, '\\"'); }
    async function createUser(){
      const name = document.getElementById('name').value;
      const email = document.getElementById('email').value;
      await fetch('/users', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name, email})});
      document.getElementById('name').value=''; document.getElementById('email').value='';
      load();
    }
    async function del(id){ await fetch('/users/'+id, {method:'DELETE'}); load(); }
    function prefill(id, name, email){
      const n = prompt('name', name); if(n===null) return;
      const e = prompt('email', email); if(e===null) return;
      fetch('/users/'+id, {method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name:n,email:e})}).then(load);
    }
    load();
  </script>
</body>
</html>
"""
        return Response(html, mimetype='text/html')

    return app


if __name__ == '__main__':
    create_app().run(host='127.0.0.1', port=5000)
