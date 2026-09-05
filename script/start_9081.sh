#!/bin/bash
cd /home/source/Django/shop
nohup env SHOP_USE_MINIO=1 DJANGO_SETTINGS_MODULE=shop.settings.dev_settings /root/anaconda3/envs/shop313/bin/python manage.py runserver 0.0.0.0:9081 --noreload </dev/null >/home/source/Django/shop/logs/runserver-9081.log 2>&1 &
sleep 2
ps aux | grep 9081 | grep -v grep
