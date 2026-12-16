'把所有者宿主持久化的分享记录投成列表里的一行'
from ..所有者.所有者持久化 import 转换存储访问模式

__all__=[]

def 所有者分享视图(分享):
    '存储记录投到所有者列表。旧的 approval 在线上写成 selected'
    视图={
        'shareId':分享['shareId'],
        'sessionId':分享['sessionId'],
        'sessionTitle':分享['sessionTitle'],
        'link':分享['link'],
        'createdAt':分享['createdAt'],
        'allowsFork':分享['allowsFork'],
        'sessionMode':分享['sessionMode'],
        'viewerCapabilities':分享.get('viewerCapabilities') or [],
        'online':分享['online'],
    }
    if 'expiresAt' in 分享 and 分享['expiresAt'] is not None:
        视图['expiresAt']=分享['expiresAt']
    if 'access' in 分享 and 分享['access'] is not None:
        访问=dict(分享['access'])
        访问['mode']=转换存储访问模式(访问['mode'])
        视图['access']=访问
    return 视图
