'从导航参数或存下的绑定解析这一页要看的任务'
from dataclasses import dataclass as 数据类

__all__=['用任务标签目标']


@数据类(frozen=True)
class 任务标签解析:
    '导航有没有给出、导航本身、恢复出来的绑定，以及这一轮实际用的参数'
    已导航:bool
    导航:object
    已恢复:object
    参数:object

def 用任务标签目标(会话标识,页,绑定):
    '有导航就用导航。恢复的页才读绑定，并在那一轮之后丢掉不配的条目'
    参数=页['navigation']['params'] if isinstance(页.get('navigation'),dict) else None
    导航=None
    已导航=参数 is not None
    if isinstance(参数,dict) and 'sessionId' in 参数 and 'id' in 参数:
        导航={'sessionId':参数['sessionId'],'id':参数['id']}
    页档={'id':页['id'],'kind':页['kind'],'contentId':页['contentId']}
    恢复=None if 已导航 else 绑定.读取(会话标识,页档)
    if not 已导航:
        绑定.丢掉不配(会话标识,页档)
    return 任务标签解析(已导航=已导航,导航=导航,已恢复=恢复,
        参数=导航 if 导航 is not None else 恢复)
