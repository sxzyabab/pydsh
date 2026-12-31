from __future__ import annotations
lazy import os

__all__=['空工作区标记','捕获工作区快照','捕获期望工作区快照']#仅中文公开名

空工作区标记='.empty'

def 文本内容(字节:bytes)->str|None:
    '往返一致的 UTF-8 才算文本'
    if b'\x00' in 字节:
        return None
    try:
        文本=字节.decode('utf-8')
    except UnicodeDecodeError:
        return None
    return 文本 if 文本.encode('utf-8')==字节 else None

def 捕获工作区快照(根:str,选项:dict|None=None)->list:
    '捕获一个工作区，不解析链接、不依赖主机路径分隔符'
    if 选项 is None:
        选项={}
    忽略=set(选项.get('ignoredRootEntries') or [])
    def 访问(目录:str,段列表:list)->list:
        '递归收集条目'
        名称列表=sorted(os.listdir(目录),key=lambda 名:名.encode('utf-8'))#按字节名排序
        捕获=[]
        for 名 in 名称列表:
            if len(段列表)==0 and 名 in 忽略:#根层过滤
                continue
            子段=[*段列表,名]
            路径='/'.join(子段)#POSIX 相对路径
            绝对=os.path.join(目录,名)
            if os.path.islink(绝对):
                捕获.append({'path':路径,'kind':'symlink','target':os.readlink(绝对)})
            elif os.path.isdir(绝对):
                子列表=访问(绝对,子段)
                if len(子列表)==0:
                    捕获.append({'path':路径,'kind':'empty-directory'})
                else:
                    捕获.extend(子列表)
            elif os.path.isfile(绝对):
                with open(绝对,'rb') as 句柄:
                    字节=句柄.read()
                内容=文本内容(字节)
                if 内容 is None:
                    import base64
                    捕获.append({'path':路径,'kind':'binary','base64':base64.b64encode(字节).decode('ascii')})
                else:
                    捕获.append({'path':路径,'kind':'text','content':内容})
        return 捕获
    return 访问(根,[])

def 捕获期望工作区快照(根:str)->list:
    '捕获已提交的 workspace.expected/ 树，排除仅 Git 用的空标记'
    return 捕获工作区快照(根,{'ignoredRootEntries':[空工作区标记]})
