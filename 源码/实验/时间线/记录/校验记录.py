'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from __future__ import annotations
from ..异常 import 记录无效
from .记录 import 记录工具
from .校验任务 import 任务校验工具
from .校验批注 import 批注校验工具
from .校验报告 import 报告校验工具

__all__=[
    '记录校验工具',
]


class 记录校验工具:
    '插件记录信封的入口校验'
    @staticmethod
    def 校验导入续作(值:object)->dict:
        '经用户收件箱送出的导入续作'
        数据=记录工具.校验对象(值,['id','text'])
        任务校验工具.校验笔记标识(数据['id'])
        if not isinstance(数据['text'],str) or len(数据['text'])<1:
            raise 记录无效('续作正文不能为空')
        return {'id':数据['id'],'text':数据['text']}

    @staticmethod
    def 校验树记录(值:object)->dict:
        '一次已保存的任务树更新'
        数据=记录工具.校验对象(值,['version','sessionId','callId','tree'],可选=('receipt',))
        记录工具.校验版本(数据)
        结果={
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'callId':记录工具.校验必须文本(数据['callId']),
            'tree':任务校验工具.校验树(数据['tree']),
        }
        if 'receipt' in 数据 and 数据['receipt'] is not None:
            结果['receipt']=任务校验工具.校验回执(数据['receipt'])
        elif 'receipt' in 数据:
            结果['receipt']=None
        return 结果

    @staticmethod
    def 校验导入记录(值:object)->dict:
        '导入的树和它的讨论'
        基础=记录校验工具.校验树记录(值)
        if not isinstance(值,dict):
            raise 记录无效('导入记录必须是对象')
        批注表=[]
        if not isinstance(值.get('annotations'),list):
            raise 记录无效('导入讨论必须是列表')
        for 项 in 值['annotations']:
            批注表.append(批注校验工具.校验批注(项))
        基础['annotations']=批注表
        if 'prepared' in 值 and 值['prepared'] is not None:
            if 值['prepared'] is not True:
                raise 记录无效('prepared 只能是 true')
            基础['prepared']=True
        if 'continuation' in 值 and 值['continuation'] is not None:
            基础['continuation']=记录校验工具.校验导入续作(值['continuation'])
        return 基础

    @staticmethod
    def 校验导入就绪(值:object)->dict:
        '整份导入已经写入耐久存储后的标记'
        数据=记录工具.校验对象(值,['version','sessionId','callId'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'callId':记录工具.校验必须文本(数据['callId']),
        }

    @staticmethod
    def 校验移除记录(值:object)->dict:
        '从当前计划拿掉一棵树'
        数据=记录工具.校验对象(值,['version','sessionId','treeId'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'treeId':任务校验工具.校验树标识(数据['treeId']),
        }

    @staticmethod
    def 校验选择记录(值:object)->dict:
        '选中一棵已保存的树'
        数据=记录工具.校验对象(值,['version','sessionId','callId','treeId'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'callId':记录工具.校验必须文本(数据['callId']),
            'treeId':任务校验工具.校验树标识(数据['treeId']),
        }

    @staticmethod
    def 校验批注记录(值:object)->dict:
        '用户写下的讨论或控制请求'
        数据=记录工具.校验对象(值,['version','sessionId','annotation'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'annotation':批注校验工具.校验批注(数据['annotation']),
        }

    @staticmethod
    def 校验回复记录(值:object)->dict:
        '模型对一条讨论的回复'
        数据=记录工具.校验对象(值,['version','sessionId','id','text','createdAt'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'id':任务校验工具.校验笔记标识(数据['id']),
            'text':记录工具.校验去空白(数据['text'],1,4000),
            'createdAt':记录工具.校验非负数(数据['createdAt']),
        }

    @staticmethod
    def 校验送达记录(值:object)->dict:
        '控制请求有没有被收下。sending 不能写进这条记录'
        数据=记录工具.校验对象(值,['version','sessionId','id','delivery'])
        记录工具.校验版本(数据)
        送达=数据['delivery']
        if 送达!='accepted' and 送达!='unknown':
            raise 记录无效('送达只能是 accepted 或 unknown')
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'id':任务校验工具.校验笔记标识(数据['id']),
            'delivery':送达,
        }

    @staticmethod
    def 校验优先级记录(值:object)->dict:
        '用户改过的优先级'
        数据=记录工具.校验对象(值,[
            'version','sessionId','treeId','taskId','priority','createdAt',
        ])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'treeId':任务校验工具.校验树标识(数据['treeId']),
            'taskId':任务校验工具.校验任务标识(数据['taskId']),
            'priority':任务校验工具.校验优先级(数据['priority']),
            'createdAt':记录工具.校验非负数(数据['createdAt']),
        }

    @staticmethod
    def 校验报告记录(值:object)->dict:
        '一份已校验的区间报告'
        数据=记录工具.校验对象(值,['version','sessionId','report'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'report':报告校验工具.校验报告(数据['report']),
        }

    @staticmethod
    def 校验失败记录(值:object)->dict:
        '一次失败的区间报告'
        数据=记录工具.校验对象(值,['version','sessionId','id','message'])
        记录工具.校验版本(数据)
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'id':任务校验工具.校验报告标识(数据['id']),
            'message':记录工具.校验必须文本(数据['message']),
        }

    @staticmethod
    def 校验请求记录(值:object)->dict:
        '报告请求，以及它复用的会话前缀长度'
        数据=记录工具.校验对象(值,[
            'version','sessionId','id','contextSeq','prefixLength','request',
        ])
        记录工具.校验版本(数据)
        if not isinstance(数据['request'],(dict,list,str,int,float,bool)) and 数据['request'] is not None:
            raise 记录无效('请求体必须是 JSON')
        return {
            'version':1,
            'sessionId':记录工具.校验必须文本(数据['sessionId']),
            'id':任务校验工具.校验报告标识(数据['id']),
            'contextSeq':记录工具.校验非负整数(数据['contextSeq']),
            'prefixLength':记录工具.校验非负整数(数据['prefixLength']),
            'request':数据['request'],
        }
