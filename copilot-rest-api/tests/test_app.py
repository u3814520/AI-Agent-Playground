from app import create_app


def test_get_root():
    app = create_app()
    client = app.test_client()
    resp = client.get('/')
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == 'Hello, World!'


def test_post_data():
    app = create_app()
    client = app.test_client()
    resp = client.post('/data', json={'key': 'value'})
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == 'Received'


def test_post_bad_request():
    app = create_app()
    client = app.test_client()
    # send non-json payload
    resp = client.post('/data', data='notjson', content_type='text/plain')
    assert resp.status_code == 400
