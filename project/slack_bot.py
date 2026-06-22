# requests 와 json 을 활용하여 slack bot 조작하기
import requests
import json
import pickle
from scraper.scraping_web import CreateAttachment, is_same_notice
from google.cloud import storage

SLACK_PLACEHOLDERS = ('', 'YOUR_BOT_TOKEN', 'YOUR_CHANNEL_ID')


def is_slack_configured(token, channel):
    if not token or not channel:
        return False
    if token in SLACK_PLACEHOLDERS or channel in SLACK_PLACEHOLDERS:
        return False
    if token.startswith('xoxb-YOUR'):
        return False
    return True


def notice_message(token, channel, text, attachments):
    attachments = json.dumps(attachments)
    response = requests.post(
        "https://slack.com/api/chat.postMessage",
        headers={"Authorization": "Bearer " + token},
        data={"channel": channel, "text": text, "attachments": attachments},
    )
    result = response.json()
    if not result.get('ok'):
        raise RuntimeError(f"Slack API error: {result.get('error', response.text)}")
    return result


def process_source(source, token, channel, bucket, notify_slack):
    target_link = source['target_link']
    target_name = source['target_name']
    pickle_name = source['pickle_name']
    color = source.get('color', '#ff0000')

    attach_list = [CreateAttachment(
        target_link,
        color=color,
        author_name=target_name,
    ).attachment()]
    attach = attach_list[0]

    blob = bucket.blob(pickle_name)

    if not blob.exists():
        with open(pickle_name, 'wb') as f:
            pickle.dump(attach_list, f)
        blob.upload_from_filename(pickle_name)
        print(f"[{target_name}] seeded pickle (no notification), bidx={attach.get('bidx')}")
        return

    blob.download_to_filename(pickle_name)
    with open(pickle_name, 'rb') as f:
        before_notice = pickle.load(f)

    print(f"[{target_name}] before_notice: {before_notice}")

    if is_same_notice(attach, before_notice[0]):
        print(f"[{target_name}] nothing to notice, bidx={attach.get('bidx')}")
        return

    print(f"[{target_name}] new notice: {attach_list}")
    with open(pickle_name, 'wb') as f:
        pickle.dump(attach_list, f)

    if notify_slack:
        slack_text = f"[{target_name}] {attach['date']} 새 공지입니다."
        notice_message(token, channel, slack_text, attach_list)
    else:
        print(f"[{target_name}] Slack not configured, skipping notification")

    blob.upload_from_filename(pickle_name)
    print(f"[{target_name}] updated pickle at cloud storage")


if __name__ == "__main__":

    with open('./configuration.json', 'r', encoding='utf-8') as f:
        json_file = json.load(f)

    token = json_file["slack_api"]["token"]
    channel = json_file["slack_api"]["channel"]
    bucket_name = json_file["gcp_cloud_storage"]["bucket_name"]
    notify_slack = is_slack_configured(token, channel)

    if not notify_slack:
        print("Slack credentials not set; will scrape and update state only.")

    # storage_client = storage.Client() # env 등록시 사용
    storage_client = storage.Client.from_service_account_json('./cloudstorage_token.json')
    bucket = storage_client.bucket(bucket_name)

    for source in json_file['sources']:
        process_source(source, token, channel, bucket, notify_slack)
