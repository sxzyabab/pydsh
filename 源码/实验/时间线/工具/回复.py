'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
import json
from ....内核.工具 import 定义工具
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线错误,时间线持久化不可用,记录无效,包成工具失败
from ..记录.记录 import _去空白
from ..记录.校验任务 import 校验笔记标识
from .基础 import _文本输出

编码=json.dumps


def _回复工具(上下文,存储,渲染):
    '保存一条回复。回复本身不改任务状态'
    def 呈现(_参数):
        '回复卡片'
        return {'card':'generic','title':'回复时间线批注','kind':'other'}

    def 执行(参数,执行):
        '已保存的回复不能换成另一段文字'
        if 执行.智能体 is None:
            raise 时间线错误('timeline_reply 需要一个智能体会话')
        会话=执行.智能体.session
        if not 上下文.sessions.落盘(会话):
            raise 时间线持久化不可用('时间线需要耐久的会话存储')
        try:
            标识=校验笔记标识(参数.get('id'))
            文本=_去空白(参数.get('text'),1,4000)
        except 记录无效 as 错误:
            raise 时间线错误(str(错误)) from 错误

        def 写下(状态):
            '同一段文字的重试不再写第二条'
            批注=None
            for 项 in 状态['view']['annotations']:
                if 项['id']==标识:
                    批注=项
                    break
            if 批注 is None:
                raise 时间线错误('未知的用户讨论')
            if 批注['reply'] is not None:
                if 批注['reply']['text']!=文本:
                    raise 时间线错误('已保存的讨论回复不能替换')
                return None
            return {
                'version':1,
                'sessionId':会话.id,
                'id':标识,
                'text':文本,
                'createdAt':当前毫秒(),
            }

        存储.追加(会话,'plugin:timeline/reply',写下)
        批注=None
        for 项 in 存储.状态于(会话)['view']['annotations']:
            if 项['id']==标识:
                批注=项
                break
        内容={'annotation':标识}
        if 批注 is None or 'control' not in 批注:
            内容['resolved']=True
        else:
            结局=批注['control'].get('outcome')
            内容['replied']=True
            内容['planState']='unconfirmed' if 结局 is None else 结局['status']
        return {'content':编码(内容,ensure_ascii=False)}

    return 定义工具({
        'name':'timeline_reply',
        'description':(
            '处理完一条讨论后保存一条回复。对于暂停或继续，'
            '先在受影响的叶子上记下所要求的状态再确认，'
            '或回复阻碍原因。仅有回复不会改变任务状态。'
        ),
        'parameters':{
            'id':{'type':'string','required':True,'description':'来自回复引用或 timeline_read 的讨论 ID。'},
            'text':{'type':'string','required':True,'description':'简短、自洽的结果或阻碍，通常 1 到 3 句，最多 4000 个字符。已保存的回复不能替换。'},
        },
        'output':{'schema':_文本输出(),'render':渲染},
        'execute':包成工具失败(执行),
        'presentCall':呈现,
    })
