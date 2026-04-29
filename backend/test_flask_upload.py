from app import create_app
import io
import traceback

app = create_app()
app.config['TESTING'] = True

try:
    with app.test_client() as client:
        with open(r"d:\new datawhiz_project\backend\uploads\Finance_data.csv", "rb") as f:
            data = {'files': (f, 'Finance_data.csv')}
            response = client.post('/api/upload', data=data, content_type='multipart/form-data')
            with open("test_out.txt", "w", encoding="utf-8") as out:
                out.write(f"Status: {response.status_code}\n")
                out.write(f"Data: {response.data.decode('utf-8')}\n")
except Exception as e:
    with open("test_out.txt", "w", encoding="utf-8") as out:
        out.write("Exception caught:\n")
        out.write(traceback.format_exc())
