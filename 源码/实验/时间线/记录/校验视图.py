'会话日志里的时间线记录。字典只在投影与日志边界进出'
from __future__ import annotations
from ..异常 import 记录无效
from .记录 import 记录工具
from .校验任务 import 任务校验工具
from .校验批注 import 批注校验工具
from .校验报告 import 报告校验工具
from .校验记录 import 记录校验工具

__all__=['视图校验工具']


class 视图校验工具:
    '宿主恢复状态与发给界面的视图记录入口校验'
    @staticmethod
    def 校验视图(值:object)->dict:
        '发给界面的时间线视图'
        if not isinstance(值,dict):
            raise 记录无效('视图必须是对象')
        树表=[]
        批注表=[]
        报告表=[]
        if not isinstance(值.get('trees'),list):
            raise 记录无效('视图缺少任务树')
        for 项 in 值['trees']:
            树表.append(任务校验工具.校验树(项))
        批注源=值['annotations'] if 'annotations' in 值 else []
        if not isinstance(批注源,list):
            raise 记录无效('讨论必须是列表')
        for 项 in 批注源:
            批注表.append(批注校验工具.校验批注(项))
        if not isinstance(值.get('reports'),list):
            raise 记录无效('视图缺少报告')
        for 项 in 值['reports']:
            报告表.append(报告校验工具.校验报告(项))
        活动树=值.get('activeTreeId')
        if 活动树 is not None:
            活动树=任务校验工具.校验树标识(活动树)
        错误=值.get('error')
        if 错误 is not None and not isinstance(错误,str):
            raise 记录无效('视图错误必须是字符串或空')
        return {
            'trees':树表,
            'annotations':批注表,
            'activeTreeId':活动树,
            'reports':报告表,
            'error':错误,
        }

    @staticmethod
    def 校验状态(值:object)->dict:
        '投影恢复状态。视图同时是发给界面的那一份'
        if not isinstance(值,dict):
            raise 记录无效('时间线状态必须是对象')
        调用表=[]
        调用源=值['calls'] if 'calls' in 值 else []
        if not isinstance(调用源,list) or len(调用源)>64:
            raise 记录无效('调用表超出 64')
        for 项 in 调用源:
            调用表.append(视图校验工具.校验调用(项))
        预备=值.get('preparedImport')
        if 预备 is not None:
            预备=记录校验工具.校验导入记录(预备)
        有轮次=值['hasTurn'] if 'hasTurn' in 值 else False
        if 有轮次 is not True and 有轮次 is not False:
            raise 记录无效('hasTurn 必须是布尔')
        等待切断=值['awaitingSeed'] if 'awaitingSeed' in 值 else False
        if 等待切断 is not True and 等待切断 is not False:
            raise 记录无效('awaitingSeed 必须是布尔')
        return {
            'sessionId':记录工具.校验必须文本(值.get('sessionId')),
            'inherited':记录工具.校验非负整数(值.get('inherited')),
            'awaitingSeed':等待切断,
            'hasTurn':有轮次,
            'toolCount':记录工具.校验非负整数(值.get('toolCount')),
            'covered':记录工具.校验非负整数(值.get('covered')),
            'lastReportEnd':记录工具.校验数(值.get('lastReportEnd')),
            'activity':报告校验工具.校验活动(值.get('activity')),
            'preparedImport':预备,
            'calls':调用表,
            'view':视图校验工具.校验视图(值.get('view')),
        }

    @staticmethod
    def 校验调用(值:object)->dict:
        '一次工具调用和它写下的树'
        if not isinstance(值,dict):
            raise 记录无效('调用必须是对象')
        结果={'id':记录工具.校验必须文本(值.get('id')),'tree':任务校验工具.校验树标识(值.get('tree'))}
        if 'receipt' in 值:
            if 值['receipt'] is None:
                结果['receipt']=None
            else:
                结果['receipt']=任务校验工具.校验回执(值['receipt'])
        if 'continuation' in 值 and 值['continuation'] is not None:
            结果['continuation']=记录校验工具.校验导入续作(值['continuation'])
        if 'notified' in 值 and 值['notified'] is not None:
            if 值['notified'] is not True:
                raise 记录无效('notified 只能是 true')
            结果['notified']=True
        return 结果

    @staticmethod
    def 包装视图(视图:dict)->dict:
        '界面或宿主读到的视图，任务、讨论和报告改成对象'
        下一=dict(视图)
        下一['trees']=任务校验工具.包装树表(视图['trees'])
        下一['annotations']=批注校验工具.包装批注表(视图['annotations'])
        下一['reports']=报告校验工具.包装报告表(视图['reports'])
        return 下一

    @staticmethod
    def 包装状态(状态:dict)->dict:
        '宿主读到的投影状态，视图里的记录改成对象'
        下一=dict(状态)
        下一['view']=视图校验工具.包装视图(状态['view'])
        return 下一
