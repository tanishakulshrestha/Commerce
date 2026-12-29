from unittest.mock import Mock, patch

from django.test import TestCase
from django.urls import reverse

from .models import Bid, Comment, Listing, User


class ListingDetailTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("seller", password="seller-pass-123")
        self.bidder = User.objects.create_user("buyer", password="buyer-pass-123")
        self.listing = Listing.objects.create(
            title="Vintage necklace",
            description="A carefully kept vintage piece.",
            starting_bid="100.00",
            category="Fashion",
            image_url="",
            owner=self.owner,
        )

    def test_detail_renders_without_image_and_shows_model_estimate(self):
        model = Mock()
        model.predict.return_value = [1234.5]

        with patch("auctions.views.get_model", return_value=model):
            response = self.client.get(reverse("listing", args=[self.listing.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AI-Powered Price Estimate")
        self.assertContains(response, "₹ 1234.50")
        features = model.predict.call_args.args[0]
        self.assertEqual(
            list(features.columns),
            ["category", "title_length", "description_length", "number_of_images"],
        )
        self.assertEqual(features.iloc[0]["category"], "Fashion")
        self.assertEqual(features.iloc[0]["number_of_images"], 0)
        self.assertContains(response, "detail-placeholder")

    def test_model_failure_does_not_break_detail_page(self):
        with patch("auctions.views.get_model", side_effect=ImportError("model runtime unavailable")):
            response = self.client.get(reverse("listing", args=[self.listing.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.listing.title)
        self.assertNotContains(response, "AI-Powered Price Estimate")

    def test_bidding_comments_and_watchlist_still_work(self):
        self.client.force_login(self.bidder)

        bid_response = self.client.post(
            reverse("place_bid", args=[self.listing.id]), {"bid": "125.00"}
        )
        self.assertEqual(bid_response.status_code, 302)
        self.assertTrue(Bid.objects.filter(listing=self.listing, bidder=self.bidder, amount="125.00").exists())

        comment_response = self.client.post(
            reverse("add_comment", args=[self.listing.id]), {"comment": "Is this still available?"}
        )
        self.assertEqual(comment_response.status_code, 302)
        self.assertTrue(Comment.objects.filter(listing=self.listing, user=self.bidder).exists())

        watchlist_response = self.client.post(reverse("toggle_watchlist", args=[self.listing.id]))
        self.assertEqual(watchlist_response.status_code, 302)
        self.assertTrue(self.listing.watchlist.filter(pk=self.bidder.pk).exists())
