'把所有者宿主持久化的分享记录投成列表里的一行'
from __future__ import annotations
lazy from ..所有者.所有者持久化 import 转换存储访问模式

__all__=[]

def 所有者分享视图(分享:object)->dict:
    '存储记录投到所有者列表。旧的 approval 在线上写成 selected'
    视图={
        'shareId':分享.分享标识,
        'sessionId':分享.会话标识,
        'sessionTitle':分享.会话标题,
        'link':分享.链接,
        'createdAt':分享.创建于,
        'allowsFork':分享.允许分叉,
        'sessionMode':分享.会话模式,
        'viewerCapabilities':[] if 分享.查看者能力 is None else 分享.查看者能力,
        'online':分享.在线,
    }
    if 分享.到期 is not None:
        视图['expiresAt']=分享.到期
    if 分享.访问 is not None:
        访问=分享.访问.转字典()
        访问['mode']=转换存储访问模式(访问['mode'])
        视图['access']=访问
    return 视图
