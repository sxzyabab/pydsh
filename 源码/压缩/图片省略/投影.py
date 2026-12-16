from .异常 import 图片省略错误
from .投影消息 import 省略消息图片

__all__=['图片省略错误','省略消息图片','图片省略投影']

安全整数上限=9007199254740991#只在耐久 JSON 序号入口使用

def 是否记录(值):
    '耐久 JSON 对象。数组和空值不是记录'
    return isinstance(值,dict)

def 是否序号(值):
    '耐久出现下标或事件序号：非负安全整数。布尔不是整数'
    if isinstance(值,bool) or not isinstance(值,int):
        return False
    return 0<=值<=安全整数上限

def 投影(事件,上下文):
    '原子校验并重建，供实时会话与离线回放共用'
    #data 只能是非空 targets，否则整次投影失败
    数据=事件['data'] if 'data' in 事件 else None
    if (not 是否记录(数据) or len(数据)!=1 or 'targets' not in 数据
            or not isinstance(数据['targets'],list) or len(数据['targets'])==0):
        raise 图片省略错误('image/offload：data 必须包含非空的 targets 数组')
    消息表={}
    节点集=set(上下文['nodes'])
    事件表=上下文['events']
    基序号=上下文['baseSeq']
    派生消息=上下文['messages']

    #按表面序号找回消息；图片下标必须是严格递增的安全整数
    for 目标 in 数据['targets']:
        if (not 是否记录(目标) or len(目标)!=2 or 'seq' not in 目标 or not 是否序号(目标['seq'])
                or 'imageIndexes' not in 目标 or not isinstance(目标['imageIndexes'],list)
                or len(目标['imageIndexes'])==0):
            raise 图片省略错误('image/offload：每个 target 必须包含 seq 和非空的 imageIndexes')
        序号=目标['seq']
        if 序号 in 消息表:
            raise 图片省略错误('image/offload: duplicate target seq '+str(序号))
        if 序号 not in 节点集:
            raise 图片省略错误('image/offload: target seq '+str(序号)+' is not a current surface node')
        来源=事件表[序号-基序号]
        来源类型=None if 来源 is None else 来源['type']
        if 来源类型!='user/message' and 来源类型!='tool/result':
            raise 图片省略错误('image/offload：target seq '+str(序号)+' 必须是 user/message 或 tool/result')
        前一个=-1
        for 下标 in 目标['imageIndexes']:
            if not 是否序号(下标) or 下标<=前一个:
                raise 图片省略错误('image/offload：imageIndexes 必须是严格递增的非负安全整数')
            前一个=下标
        消息=派生消息[序号] if 序号 in 派生消息 else None
        if 消息 is None:
            来源数据=来源['data']
            if 来源类型=='user/message':
                消息=来源数据
            else:
                消息=来源数据['message']
        消息表[序号]=省略消息图片(消息,目标['imageIndexes'])
    return 消息表

图片省略投影={
    'type':'image/offload',
    'project':投影,
}
