import os
import tempfile
import unittest
import app as smartfind

class SmartFindApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.tmp.close()
        smartfind.DB_PATH = smartfind.Path(self.tmp.name)
        smartfind.init_db()
        self.client = smartfind.app.test_client()
        self.item = {
            "report_type":"lost", "item_name":"Black Samsung phone", "category":"Electronics",
            "colour":"Black", "description":"Samsung smartphone with a blue case",
            "location":"Aungier Street library", "item_date":"2026-12-10",
            "contact_name":"Test Student", "contact_email":"student@example.com"
        }

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_create_and_read_item(self):
        response = self.client.post('/api/items', json=self.item)
        self.assertEqual(response.status_code, 201)
        item_id = response.get_json()['id']
        self.assertEqual(self.client.get(f'/api/items/{item_id}').status_code, 200)

    def test_update_item(self):
        item_id = self.client.post('/api/items', json=self.item).get_json()['id']
        changed = {**self.item, "item_name":"Updated phone"}
        response = self.client.put(f'/api/items/{item_id}', json=changed)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['item_name'], 'Updated phone')

    def test_delete_item(self):
        item_id = self.client.post('/api/items', json=self.item).get_json()['id']
        self.assertEqual(self.client.delete(f'/api/items/{item_id}').status_code, 200)
        self.assertEqual(self.client.get(f'/api/items/{item_id}').status_code, 404)

    def test_validation_rejects_missing_fields(self):
        self.assertEqual(self.client.post('/api/items', json={}).status_code, 400)

    def test_claim_workflow(self):
        item_id = self.client.post('/api/items', json=self.item).get_json()['id']
        claim = self.client.post('/api/claims', json={"item_id":item_id,"claimant_name":"Test Claimant","claimant_email":"claimant@example.com","ownership_details":"A private identifying mark"})
        self.assertEqual(claim.status_code, 201)
        claim_id = claim.get_json()['id']
        self.assertEqual(self.client.patch(f'/api/claims/{claim_id}', json={"status":"approved"}).status_code, 200)

    def test_matching_endpoint(self):
        lost_id = self.client.post('/api/items', json=self.item).get_json()['id']
        found = {**self.item, "report_type":"found", "item_name":"Samsung black smartphone", "location":"Aungier Street library entrance"}
        self.client.post('/api/items', json=found)
        response = self.client.get(f'/api/matches/{lost_id}')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(len(response.get_json()) >= 1)

if __name__ == '__main__':
    unittest.main()
