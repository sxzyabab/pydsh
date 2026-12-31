'侧栏和设置页共用这一次插件寿命里的头像状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
__all__=['账号头像装载']


class 账号头像装载:
    '持有头像地址。地址换了或插件卸下之后不再回调。图片加载失败由界面上的图片回报'
    def __init__(自身,发布:可调用):
        '发布把图片状态写进账号快照'
        自身.发布=发布
        自身.快照=None
        自身.已拆除=False

    def 设地址(自身,地址:object):
        '地址变了才换一次。空地址清掉图片'
        if 自身.已拆除:
            return
        来源=地址 or None
        if isinstance(自身.快照,dict) and 自身.快照.get('url')==来源:
            return
        if 来源 is None:
            自身.写入(None)
        else:
            自身.写入({'url':来源,'status':'ready'})

    def 重试(自身):
        '只重试已经失败的图片'
        if not 自身.已拆除 and isinstance(自身.快照,dict) and 自身.快照.get('status')=='failed':
            自身.写入({'url':自身.快照['url'],'status':'ready'})

    def 失败(自身,快照:dict):
        '已经画出来的图片出错时，两边都回到缺省图标。过期的尝试忽略'
        if 自身.已拆除 or 自身.快照 is not 快照 or 快照.get('status')!='ready':
            return
        自身.写入({'url':快照['url'],'status':'failed'})

    def 重置(自身):
        '放开图片但不发布。换账号帧时由业主自己清空头像'
        自身.快照=None

    def 拆除(自身):
        '之后不再发布'
        自身.已拆除=True
        自身.重置()

    def 写入(自身,快照:dict|None):
        '记下并交给账号快照'
        自身.快照=快照
        自身.发布(快照)
