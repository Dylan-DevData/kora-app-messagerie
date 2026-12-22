import unittest
import base64
from io import BytesIO
from pathlib import Path
from PIL import Image
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
import main
from db.database import Base, get_db
from models import User, Post

class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        cls.Session = sessionmaker(bind=cls.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(cls.engine)
        def override_db():
            db = cls.Session()
            try: yield db
            finally: db.close()
        main.app.dependency_overrides[get_db] = override_db
        cls.client = TestClient(main.app)
    @classmethod
    def tearDownClass(cls):
        main.app.dependency_overrides.clear()
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()
    def setUp(self):
        with self.Session() as db:
            db.query(Post).delete(); db.query(User).delete(); db.commit()
    def register(self, email, username, name):
        response = self.client.post("/api/v1/auth/register", json={"email":email,"username":username,"display_name":name,"password":"test-password-123"})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["username"], username)
        self.assertNotIn("access_token", response.json())
        login = self.client.post("/api/v1/auth/login", json={"email":email,"password":"test-password-123"})
        self.assertEqual(login.status_code, 200, login.text)
        return login.json()["access_token"]
    def test_auth_profile_follow_post_comment_and_report(self):
        token = self.register("amina@example.cm", "amina_cm", "Amina")
        other_token = self.register("biko@example.cm", "biko_cm", "Biko")
        third_token = self.register("carine@example.cm", "carine_cm", "Carine")
        auth = {"Authorization":f"Bearer {token}"}
        other_auth = {"Authorization":f"Bearer {other_token}"}
        third_auth = {"Authorization":f"Bearer {third_token}"}
        post = self.client.post("/api/v1/posts", headers=auth, json={"content":"Salut Douala !"})
        self.assertEqual(post.status_code, 201, post.text)
        post_id = post.json()["id"]
        self.assertEqual(self.client.get("/api/v1/feed", headers=auth).json()[0]["content"], "Salut Douala !")
        self.assertEqual(self.client.put(f"/api/v1/posts/{post_id}/like", headers=other_auth).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/posts/{post_id}/comments", headers=other_auth, json={"content":"Bien dit !"}).status_code, 201)
        self.assertEqual(self.client.post(f"/api/v1/reports?post_id={post_id}", headers=other_auth, json={"reason":"Contenu inapproprié"}).status_code, 201)
        reports = self.client.get("/api/v1/admin/reports", headers=auth)
        self.assertEqual(reports.status_code, 403)
        with self.Session() as db:
            user = db.query(User).filter_by(username="amina_cm").one()
            user.is_admin = True
            db.commit()
        report_rows = self.client.get("/api/v1/admin/reports", headers=auth)
        self.assertEqual(report_rows.status_code, 200, report_rows.text)
        report_id = report_rows.json()[0]["id"]
        self.assertEqual(self.client.post(f"/api/v1/admin/reports/{report_id}/actions", headers=auth, json={"action":"dismiss","reason":"Relecture sans suite"}).status_code, 200)
        community = self.client.post("/api/v1/communities", headers=auth, json={"name":"Tech Douala","city":"Douala","description":"Échanges locaux"})
        self.assertEqual(community.status_code, 201, community.text)
        slug = community.json()["slug"]
        channel = self.client.post(f"/api/v1/communities/{slug}/channels", headers=auth, json={"name":"Discussions","kind":"discussion"})
        self.assertEqual(channel.status_code, 201, channel.text)
        channel_id = channel.json()["id"]
        self.assertEqual(self.client.patch(f"/api/v1/communities/{slug}/channels/{channel_id}", headers=other_auth, json={"name":"Discussions locales","description":"Échanges","kind":"discussion"}).status_code, 403)
        updated_channel = self.client.patch(f"/api/v1/communities/{slug}/channels/{channel_id}", headers=auth, json={"name":"Discussions locales","description":"Échanges de la communauté","kind":"discussion"})
        self.assertEqual(updated_channel.status_code, 200, updated_channel.text)
        self.assertEqual(self.client.put(f"/api/v1/communities/{slug}/membership", headers=other_auth).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/communities/{slug}/channels/{channel_id}/posts", headers=other_auth, json={"content":"Bonjour la communauté"}).status_code, 201)
        self.assertEqual(len(self.client.get(f"/api/v1/communities/{slug}/channels/{channel_id}/posts", headers=auth).json()), 1)
        private_channel = self.client.post(f"/api/v1/communities/{slug}/channels", headers=auth, json={"name":"Équipe projet","kind":"discussion","is_private":True})
        self.assertEqual(private_channel.status_code, 201, private_channel.text)
        private_channel_id = private_channel.json()["id"]
        self.assertTrue(private_channel.json()["is_private"])
        self.assertNotIn(private_channel_id, [item["id"] for item in self.client.get(f"/api/v1/communities/{slug}/channels", headers=third_auth).json()])
        self.assertEqual(self.client.get(f"/api/v1/communities/{slug}/channels/{private_channel_id}/posts", headers=other_auth).status_code, 404)
        self.assertEqual(self.client.put(f"/api/v1/communities/{slug}/channels/{private_channel_id}/members/biko_cm", headers=auth).status_code, 200)
        self.assertIn(private_channel_id, [item["id"] for item in self.client.get(f"/api/v1/communities/{slug}/channels", headers=other_auth).json()])
        private_post = self.client.post(f"/api/v1/communities/{slug}/channels/{private_channel_id}/posts", headers=other_auth, json={"content":"Échange réservé"})
        self.assertEqual(private_post.status_code, 201, private_post.text)
        private_comment = self.client.post(f"/api/v1/communities/{slug}/channels/{private_channel_id}/posts/{private_post.json()['id']}/comments", headers=other_auth, json={"content":"Merci pour le détail."})
        self.assertEqual(private_comment.status_code, 201, private_comment.text)
        self.assertEqual(self.client.get(f"/api/v1/communities/{slug}/channels/{private_channel_id}/posts/{private_post.json()['id']}/comments", headers=auth).json()[0]["content"], "Merci pour le détail.")
        self.assertEqual(self.client.delete(f"/api/v1/communities/{slug}/channels/{private_channel_id}/members/biko_cm", headers=auth).status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/communities/{slug}/channels/{private_channel_id}/posts", headers=other_auth).status_code, 404)
        broadcast = self.client.post(f"/api/v1/communities/{slug}/channels", headers=auth, json={"name":"Annonces","kind":"broadcast"})
        self.assertEqual(broadcast.status_code, 201, broadcast.text)
        self.assertEqual(self.client.post(f"/api/v1/communities/{slug}/channels/{broadcast.json()['id']}/posts", headers=other_auth, json={"content":"Annonce membre"}).status_code, 403)
        self.assertEqual(self.client.patch(f"/api/v1/communities/{slug}/members/biko_cm", headers=auth, json={"role":"moderator"}).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/communities/{slug}/channels/{broadcast.json()['id']}/posts", headers=other_auth, json={"content":"Annonce modérée"}).status_code, 201)
        self.assertEqual(self.client.get(f"/api/v1/communities/{slug}/members", headers=auth).status_code, 200)
        poll = self.client.post(f"/api/v1/communities/{slug}/channels/{channel_id}/posts/polls", headers=other_auth, json={"question":"Quel sujet ensuite ?","options":["Culture","Tech","Agriculture"],"duration_hours":24})
        self.assertEqual(poll.status_code, 201, poll.text)
        poll_json = poll.json()["poll"]
        self.assertEqual(poll_json["total_votes"], 0)
        vote = self.client.put(f"/api/v1/communities/{slug}/channels/{channel_id}/posts/polls/{poll_json['id']}/votes", headers=auth, json={"option_id":poll_json["options"][1]["id"]})
        self.assertEqual(vote.status_code, 200, vote.text)
        self.assertEqual(vote.json()["total_votes"], 1)
        self.assertEqual(vote.json()["my_option_id"], poll_json["options"][1]["id"])
        switched = self.client.put(f"/api/v1/communities/{slug}/channels/{channel_id}/posts/polls/{poll_json['id']}/votes", headers=auth, json={"option_id":poll_json["options"][0]["id"]})
        self.assertEqual(switched.json()["total_votes"], 1)
        self.assertEqual(sum(option["votes"] for option in switched.json()["options"]), 1)
        self.assertEqual(self.client.delete(f"/api/v1/communities/{slug}/channels/{channel_id}/posts/{poll.json()['id']}", headers=auth).status_code, 200)
        removable_channel = self.client.post(f"/api/v1/communities/{slug}/channels", headers=auth, json={"name":"Temporaire","kind":"discussion"}).json()
        self.assertEqual(self.client.delete(f"/api/v1/communities/{slug}/channels/{removable_channel['id']}", headers=auth).status_code, 200)
        private_community = self.client.post("/api/v1/communities", headers=auth, json={"name":"Cercle privé","city":"Yaoundé","is_public":False})
        self.assertEqual(private_community.status_code, 201, private_community.text)
        private_slug = private_community.json()["slug"]
        self.assertEqual(self.client.get(f"/api/v1/communities/{private_slug}", headers=other_auth).status_code, 404)
        self.assertEqual(self.client.put(f"/api/v1/communities/{private_slug}/membership", headers=other_auth).status_code, 403)
        invite = self.client.post(f"/api/v1/communities/{private_slug}/invites", headers=auth, json={"max_uses":1,"expires_in_days":3})
        self.assertEqual(invite.status_code, 201, invite.text)
        joined_private = self.client.put(f"/api/v1/communities/{private_slug}/membership", headers=other_auth, json={"invite_token":invite.json()["token"]})
        self.assertEqual(joined_private.status_code, 200, joined_private.text)
        self.assertEqual(self.client.get(f"/api/v1/communities/{private_slug}", headers=other_auth).status_code, 200)
        self.assertEqual(self.client.put(f"/api/v1/communities/{private_slug}/membership", headers=third_auth, json={"invite_token":invite.json()["token"]}).status_code, 403)
        event = self.client.post("/api/v1/events", headers=auth, json={"title":"Rencontre Koneya","city":"Douala","venue":"Bonanjo","starts_at":(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),"description":"Rencontre communautaire"})
        self.assertEqual(event.status_code, 201, event.text)
        self.assertEqual(self.client.put(f"/api/v1/events/{event.json()['id']}/attendance", headers=other_auth, json={"status":"going"}).status_code, 200)
        private_event = self.client.post("/api/v1/events", headers=auth, json={"title":"Atelier privé","city":"Douala","starts_at":(datetime.now(timezone.utc)+timedelta(days=3)).isoformat(),"visibility":"private"})
        self.assertEqual(private_event.status_code, 201, private_event.text)
        private_event_id = private_event.json()["id"]
        self.assertNotIn(private_event_id, [item["id"] for item in self.client.get("/api/v1/events", headers=other_auth).json()])
        self.assertEqual(self.client.put(f"/api/v1/events/{private_event_id}/attendance", headers=third_auth, json={"status":"going"}).status_code, 404)
        self.assertEqual(self.client.post(f"/api/v1/events/{private_event_id}/invitations", headers=auth, json={"username":"biko_cm"}).status_code, 201)
        self.assertIn(private_event_id, [item["id"] for item in self.client.get("/api/v1/events", headers=other_auth).json()])
        self.assertEqual(self.client.put(f"/api/v1/events/{private_event_id}/attendance", headers=other_auth, json={"status":"going"}).status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/events/{private_event_id}/participants", headers=other_auth).json()[0]["username"], "biko_cm")
        self.assertEqual(self.client.delete(f"/api/v1/events/{private_event_id}", headers=other_auth).status_code, 403)
        self.assertEqual(self.client.post("/api/v1/stories", headers=auth, json={"content":"Un bonjour de Douala"}).status_code, 201)
        self.assertEqual(self.client.get("/api/v1/stories", headers=other_auth).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/listings", headers=auth, json={"title":"Panier de mangues","price_xaf":2500,"city":"Douala"}).status_code, 201)
        self.assertEqual(self.client.get("/api/v1/listings?city=Douala", headers=other_auth).json()[0]["price_xaf"], 2500)
        self.assertEqual(self.client.post("/api/v1/bots", headers=auth, json={"username":"koneya_helper","display_name":"Koneya Helper"}).status_code, 201)
        self.assertEqual(self.client.put("/api/v1/location/me", headers=auth, json={"latitude":4.05,"longitude":9.7,"duration_minutes":15,"visibility":"followers"}).status_code, 200)
        self.assertEqual(self.client.delete("/api/v1/location/me", headers=auth).json()["sharing"], False)
        self.assertEqual(self.client.put("/api/v1/users/amina_cm/follow", headers=other_auth).status_code, 200)
        self.assertEqual(self.client.put("/api/v1/users/amina_cm/follow", headers=third_auth).status_code, 200)
        selected_share = self.client.put("/api/v1/location/me", headers=auth, json={"latitude":4.050123,"longitude":9.700321,"duration_minutes":60,"precision_m":500,"visibility":"selected","visible_to":["biko_cm"]})
        self.assertEqual(selected_share.status_code, 200, selected_share.text)
        self.assertNotIn("latitude", selected_share.json())
        self.assertNotIn("longitude", selected_share.json())
        self.assertEqual(self.client.put("/api/v1/location/me", headers=auth, json={"latitude":4.05,"longitude":9.7,"duration_minutes":60,"visibility":"selected","visible_to":[]}).status_code, 422)
        for token, latitude in ((other_token, 4.0502), (third_token, 4.0503)):
            self.assertEqual(self.client.put("/api/v1/location/me", headers={"Authorization":f"Bearer {token}"}, json={"latitude":latitude,"longitude":9.7002,"duration_minutes":60,"visibility":"followers"}).status_code, 200)
        visible_locations = self.client.get("/api/v1/location/nearby?radius_km=1", headers=other_auth).json()
        amina_location = next(person for person in visible_locations if person["username"] == "amina_cm")
        self.assertIn("latitude", amina_location)
        self.assertIn("longitude", amina_location)
        self.assertNotEqual((amina_location["latitude"], amina_location["longitude"]), (4.050123, 9.700321))
        self.assertNotIn("amina_cm", [person["username"] for person in self.client.get("/api/v1/location/nearby?radius_km=1", headers=third_auth).json()])
        my_location = self.client.get("/api/v1/location/me", headers=auth).json()
        self.assertEqual(my_location["visible_to"], ["biko_cm"])
        self.assertNotEqual((my_location["latitude"], my_location["longitude"]), (4.050123, 9.700321))
        self.assertEqual(self.client.get("/api/v1/location/followers", headers=auth).status_code, 200)
        notifications = self.client.get("/api/v1/notifications", headers=auth)
        self.assertEqual(notifications.status_code, 200, notifications.text)
        self.assertTrue({"follow", "like", "comment"}.issubset({item["kind"] for item in notifications.json()}))
        self.assertGreater(self.client.put("/api/v1/notifications/read-all", headers=auth).json()["updated"], 0)
        self.assertTrue(all(item["read"] for item in self.client.get("/api/v1/notifications", headers=auth).json()))
        self.assertEqual(self.client.put("/api/v1/blocks/biko_cm", headers=auth).status_code, 200)
        self.assertNotIn("amina_cm", [person["username"] for person in self.client.get("/api/v1/location/nearby?radius_km=1", headers=other_auth).json()])
        blocked_profile = self.client.get("/api/v1/users/biko_cm", headers=auth)
        self.assertEqual(blocked_profile.status_code, 200, blocked_profile.text)
        self.assertEqual(blocked_profile.json()["posts"], [])
        self.assertEqual(self.client.delete("/api/v1/blocks/biko_cm", headers=auth).status_code, 200)
        image_buffer = BytesIO()
        Image.new("RGB", (3, 3), color=(214, 124, 62)).save(image_buffer, format="PNG")
        image_bytes = image_buffer.getvalue()
        uploaded = self.client.post("/api/v1/uploads/avatar", headers=auth, json={"media_type":"image/png","content_base64":base64.b64encode(image_bytes).decode()})
        self.assertEqual(uploaded.status_code, 201, uploaded.text)
        self.assertEqual(self.client.get(uploaded.json()["avatar_url"]).content, image_bytes)
        image_post = self.client.post("/api/v1/posts", headers=auth, json={"content":"Souvenir de Douala","media_url":uploaded.json()["avatar_url"]})
        self.assertEqual(image_post.status_code, 201, image_post.text)
        self.assertEqual(image_post.json()["media_url"], uploaded.json()["avatar_url"])
        self.assertEqual(self.client.post("/api/v1/posts", headers=auth, json={"content":"","media_url":"https://example.com/fake.jpg"}).status_code, 422)
        image_story = self.client.post("/api/v1/stories", headers=auth, json={"content":"", "media_url":uploaded.json()["avatar_url"]})
        self.assertEqual(image_story.status_code, 201, image_story.text)
        self.assertEqual(image_story.json()["media_url"], uploaded.json()["avatar_url"])
        mismatch = self.client.post("/api/v1/uploads/avatar", headers=auth, json={"media_type":"image/jpeg","content_base64":base64.b64encode(image_bytes).decode()})
        self.assertEqual(mismatch.status_code, 415)
        (Path(__file__).resolve().parents[1] / "uploads" / uploaded.json()["avatar_url"].rsplit("/",1)[-1]).unlink()
        self.assertEqual(self.client.post("/api/v1/reports?username=biko_cm", headers=auth, json={"reason":"Comportement abusif"}).status_code, 201)
        pending = self.client.get("/api/v1/admin/reports", headers=auth).json()
        profile_report = next(item for item in pending if item["target_username"] == "biko_cm")
        self.assertEqual(self.client.post(f"/api/v1/admin/reports/{profile_report['id']}/actions", headers=auth, json={"action":"suspend_user","reason":"Abus confirme"}).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/me", headers=other_auth).status_code, 403)
        self.assertEqual(self.client.patch("/api/v1/users/me", headers=auth, json={"display_name":"Amina N.","bio":"Douala","avatar_url":None}).json()["display_name"], "Amina N.")
        self.assertEqual(self.client.post("/api/v1/auth/login", json={"email":"amina@example.cm","password":"test-password-123"}).status_code, 200)

if __name__ == "__main__": unittest.main()
