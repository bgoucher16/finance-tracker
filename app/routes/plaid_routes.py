import os
from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from plaid.api import plaid_api
from plaid.configuration import Configuration
from plaid.api_client import ApiClient
from plaid.model.country_code import CountryCode
from plaid.model.products import Products
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.transactions_sync_request import TransactionsSyncRequest

plaid_bp = Blueprint("plaid", __name__)

configuration = Configuration(
    host={
        "sandbox": "https://sandbox.plaid.com",
        "development": "https://development.plaid.com",
        "production": "https://production.plaid.com",
    }[os.getenv("PLAID_ENV", "sandbox")],
    api_key={
        "clientId": os.getenv("PLAID_CLIENT_ID"),
        "secret": os.getenv("PLAID_SECRET"),
    },
)

api_client = ApiClient(configuration)
client = plaid_api.PlaidApi(api_client)


@plaid_bp.route("/plaid/create_link_token", methods=["POST"])
@login_required
def create_link_token():
    request_data = LinkTokenCreateRequest(
        user=LinkTokenCreateRequestUser(
            client_user_id=str(current_user.id)
        ),
        client_name="Finance Tracker",
        products=[Products("transactions")],
        country_codes=[CountryCode("US")],
        language="en",
    )

    response = client.link_token_create(request_data)
    return jsonify(response.to_dict())


@plaid_bp.route("/plaid/exchange_public_token", methods=["POST"])
@login_required
def exchange_public_token():
    data = request.get_json()
    public_token = data.get("public_token")

    exchange_request = ItemPublicTokenExchangeRequest(
        public_token=public_token
    )

    exchange_response = client.item_public_token_exchange(exchange_request)

    # TODO:
    # Save exchange_response["access_token"] and exchange_response["item_id"]
    # in your LinkedAccount model for current_user

    return jsonify({
        "message": "Public token exchanged successfully",
        "item_id": exchange_response["item_id"],
    })


@plaid_bp.route("/plaid/sync_transactions", methods=["POST"])
@login_required
def sync_transactions():
    data = request.get_json()
    access_token = data.get("access_token")
    cursor = data.get("cursor")

    sync_request = TransactionsSyncRequest(
        access_token=access_token,
        cursor=cursor
    )

    sync_response = client.transactions_sync(sync_request)

    # TODO:
    # Loop through sync_response["added"]
    # Normalize each transaction into your Expense table
    # Save sync_response["next_cursor"] for future incremental syncs

    return jsonify({
        "added_count": len(sync_response["added"]),
        "has_more": sync_response["has_more"],
        "next_cursor": sync_response["next_cursor"],
    })