import compileall
import sys

print("Compiling shop and celery_tasks to check for syntax warnings...")
res = compileall.compile_dir('/home/source/Django/shop/shop', force=True, quiet=0)
res2 = compileall.compile_dir('/home/source/Django/shop/celery_tasks', force=True, quiet=0)
print(f"Compilation finished. shop: {res}, celery_tasks: {res2}")
