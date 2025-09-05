# requests 와 json 을 활용하여 slack bot 조작하기
import requests
import json
import pickle
import os
from scraper.scraping_web import CreateAttachment
from google.cloud import storage


def notice_message(token, channel, text, attachments):
    attachments = json.dumps(attachments)
    response = requests.post("https://slack.com/api/chat.postMessage",
        headers={"Authorization": "Bearer "+token},
        data={"channel": channel, "text": text ,"attachments": attachments})


if __name__=="__main__":
    
    json_file = json.load(open('./configuration.json', 'r'))
    target_link = json_file['object_1']['target_link']
    target_name = json_file['object_1']['target_name']
    token = json_file["slack_api"]["token"]
    channel = json_file["slack_api"]["channel"]
    bucket_name = json_file["gcp_cloud_storage"]["bucket_name"]
    pickle_name = json_file["gcp_cloud_storage"]["pickle_name"]
    
    
    attach_list = [CreateAttachment(target_link).attachment()]
    slack_text= target_name+"의 "+attach_list[0]['date']+" 새 공지입니다."
    
    
    # cloud storage 내 저장 파일 명시
    # storage_client = storage.Client() # env 등록시 사용
    storage_client = storage.Client.from_service_account_json('./cloudstorage_token.json')
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(pickle_name)
    blob.download_to_filename(pickle_name)
    
    before_notice = pickle.load(open(pickle_name, 'rb'))
    
    print("before_notice : ", before_notice)
    
    
    if (attach_list[0]['title']==before_notice[0]['title'] and attach_list[0]['date'] == before_notice[0]['date']):
        print("nothing to notice, before: {}, {}".format(attach_list[0]['title'], attach_list[0]['date']))
    else:
        print("new notice: ", attach_list)
        pickle.dump(attach_list, open('before_notification.pickle', 'wb'))
        notice_message(token, channel, slack_text, attach_list)
        blob.upload_from_filename(pickle_name)
        print("dump pickle at cloud storage")
    
    
