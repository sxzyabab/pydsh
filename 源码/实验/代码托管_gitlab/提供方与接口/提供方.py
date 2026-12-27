'GitLab 提供方：把读取与写入角色合成注册表要的提供方 dict'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json,threading
from ...代码托管 import 托管失败,托管不可用,托管被拒
from ..读取.差异 import 是提交
from .接口 import gitlab接口
from .提供方读取 import 提供方读取
from .提供方写入 import 提供方写入
if 仅类型检查:
    from ..配置 import gitlab限额

__all__=['做成字典']

def 做成字典(运行:可调用,宿主列表:tuple,限额:gitlab限额)->dict:
    '把 glab 运行器收成代码托管注册表要的提供方 dict'
    #注册表按这些键取方法，键名保持上游原文
    实现=gitlab提供方(运行,宿主列表,限额)
    return {
        'forge':'gitlab',
        'hosts':实现.宿主,
        'label':'GitLab',
        'changeRequestNoun':'merge-request',
        'repositoryFromRemote':实现.从远端找仓库,
        'changeRequestFromUrl':实现.从网址找变更请求,
        'changeRequestUrl':实现.变更请求网址,
        'fetch':实现.抓取,
        'fetchChecks':实现.抓取检查,
        'findByHead':实现.按头查找,
        'markReady':实现.标为可评审,
        'merge':实现.合并,
        'diff':实现.差异,
        'fileText':实现.文件文本,
        'fileUrl':实现.文件网址,
        'readiness':实现.就绪,
        'submitReview':实现.提交评审,
        'writeReview':实现.写入评审,
        'rerunChecks':实现.重跑检查,
        'requestReviews':实现.请求评审,
        'reviewerCandidates':实现.评审候选人,
        'updateBranch':实现.更新分支,
        'commits':实现.提交列表,
        'compare':实现.比较,
        'mergeBase':实现.合并基址,
        'readReview':实现.读评审,
    }

class gitlab提供方(提供方读取,提供方写入):
    '通过 glab 读写 GitLab.com 与自建 GitLab 的合并请求'
    def __init__(自身,运行:可调用,宿主列表:tuple,限额:gitlab限额):
        自身.接口=gitlab接口(运行)
        自身.宿主=list({宿主.lower() for 宿主 in 宿主列表})
        自身.已服务=set(自身.宿主)
        自身.限额=限额
        自身.关闭缓存={}
        自身.版本缓存={}
        自身.填充中={}
        自身.版本字节=0
        自身.锁=threading.Lock()

    def 可写(自身,引用:dict,头提交:object)->托管失败|None:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        if 头提交 is not None and not 是提交(头提交):
            raise RuntimeError('forge-gitlab：head 提交无效 '+json.dumps(头提交,ensure_ascii=False))
        return None

    def 宿主失败(自身,宿主:str)->托管失败|None:
        if 宿主.lower() in 自身.已服务:
            return None
        return 托管不可用('forge-gitlab 不服务 '+宿主+'；请把它加到提供方的 hosts 设置里')
