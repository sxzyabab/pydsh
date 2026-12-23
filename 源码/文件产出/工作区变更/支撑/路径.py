'变更文件的路径归类与展示形态'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os,tempfile
from pathlib import PurePath
if 仅类型检查:
    from .类型 import 工作区变更文件
__all__=[
    '转斜杠路径','是否位于内','临时根列表','规范路径','是否临时路径','展示路径自','持久路径自','比较展示',
]

def 转斜杠路径(路径:str)->str:
    '把原生相对路径改成斜杠分隔'
    return '/'.join(路径.split(os.sep))

def 是否位于内(根路径:str,路径:str)->bool:
    '路径是否为根本身或位于其下'
    try:
        PurePath(路径).relative_to(根路径)
    except ValueError:#不在根下或跨盘，不算位于其下
        return False
    return True

def 临时根列表(候选:list|None=None)->list:
    '工作区写入沙箱授予的临时目录规范拼写，含符号链接解析形'
    if 候选 is None:#默认宿主tmp与平台临时区
        候选=['/tmp',tempfile.gettempdir()]
    根集=set()
    for 候选根 in 候选:
        根集.add(候选根)#原拼写
        根集.add(规范路径(候选根))#解析后
    return list(根集)

def 规范路径(路径:str)->str:
    '符号链接解析后的路径；尚不存在时经最近已存在祖先解析并拼回缺失后缀'
    缺失=[]
    尝试路径=路径
    while True:
        try:
            return os.path.join(os.path.realpath(尝试路径),*缺失) if len(缺失)>0 else os.path.realpath(尝试路径)
        except OSError:
            父路径=os.path.dirname(尝试路径)
            if 父路径==尝试路径 or os.path.dirname(父路径)==父路径:
                return 路径
            缺失.insert(0,os.path.basename(尝试路径))
            尝试路径=父路径

def 是否临时路径(路径:str,根表:list)->bool:
    '文件是否位于临时根下（工作区外的草稿不进摘要）'
    for 临时根 in 根表:
        if 是否位于内(临时根,路径):
            return True
    return False

def 展示路径自(绝对路径:str,工作目录:str,仓库根:str,家目录:str)->str:
    '变更文件的展示路径：工作区或仓库内相对，家目录下 ~，否则绝对；始终斜杠分隔'
    if 是否位于内(工作目录,绝对路径) or 是否位于内(仓库根,绝对路径):
        return 转斜杠路径(os.path.relpath(绝对路径,工作目录))
    if 家目录!='' and 是否位于内(家目录,绝对路径):
        return '~/'+转斜杠路径(os.path.relpath(绝对路径,家目录))
    return 转斜杠路径(绝对路径)

def 持久路径自(绝对路径:str,工作目录:str)->str:
    '耐久 path：工作目录内相对，否则绝对'
    return 转斜杠路径(os.path.relpath(绝对路径,工作目录)) if 是否位于内(工作目录,绝对路径) else 绝对路径

def 比较展示(左项:工作区变更文件,右项:工作区变更文件)->int:
    '按展示路径码元序比较两条变更文件'
    左显=左项.展示
    右显=右项.展示
    if 左显<右显:
        return -1
    if 左显>右显:
        return 1
    return 0
