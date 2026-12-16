'沙箱内独占分配检出目录的 Python 子程序。由配置的 pythonCommand 执行，不在宿主里直接建目录'
__all__=['准备目录脚本']

#子程序收到的根与目的地是字面参数。已有根保留其文件；只有创建该根的进程才写忽略自身的 .gitignore。
准备目录脚本='''
import os,sys

根目录,目的目录=sys.argv[1],sys.argv[2]
os.makedirs(os.path.dirname(根目录),exist_ok=True)
新建=False
try:
    os.mkdir(根目录)
    新建=True
except FileExistsError:
    if not os.path.isdir(根目录):
        raise
if 新建:
    with open(os.path.join(根目录,'.gitignore'),'x',encoding='utf-8') as 忽略文件:
        忽略文件.write('*\\n')
os.makedirs(os.path.dirname(目的目录),exist_ok=True)
os.mkdir(目的目录)
'''
