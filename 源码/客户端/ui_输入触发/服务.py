'根上的触发服务。只登记源，并按会话找出控制器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 输入触发错误
lazy from ...依赖.cordis import 服务
lazy from .内核.触发约定 import 引用编解码记录,触发源记录
lazy from .控制器 import 触发控制器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储

__all__=['触发服务']

class 触发服务(服务):
    '根登记表，以及按会话解析控制器'
    依赖=['sessions']#要等会话服务
    def __init__(自身,上下文:上下文,配置:object=None):
        '以 inputTriggers 挂上'
        super().__init__(上下文,'inputTriggers')
        自身.活={'sources':[],'controllers':{}}#源按登记顺序，控制器按绑定对象

    def registerSource(自身,源字典:dict)->可调用:
        '登记一个触发源。同一个触发字符加同一个名字只能有一个'
        活=自身.活
        编解码=源字典.get('codec')
        if 编解码 is not None:
            编解码=引用编解码记录(
                剪贴板文本=编解码['clipboardText'],
                序列化=编解码['serialize'],
            )
        源=触发源记录(
            触发字符=源字典['trigger'],
            源名=源字典['name'],
            候选=源字典['candidates'],
            点选=源字典['onPick'],
            顺序=源字典.get('order'),
            显示组标题=源字典.get('showGroupTitle'),
            页眉=源字典.get('header'),
            空格裁决=源字典.get('matchSpace'),
            回车裁决=源字典.get('matchEnter'),
            认领裁决=源字典.get('matchClaim'),
            预热=源字典.get('warm'),
            词表=源字典.get('lexicon'),
            订阅词表=源字典.get('subscribeLexicon'),
            打开引用=源字典.get('openReference'),
            编解码=编解码,
        )#登记边界一次性收成包内类型
        #重复的触发字符加名字直接拒绝；预热失败不拆掉这次登记
        for 已有 in 活['sources']:
            if 已有.触发字符==源.触发字符 and 已有.源名==源.源名:
                raise 输入触发错误('slash source "'+str(源.触发字符)+str(源.源名)+'" is already registered')
        活['sources'].append(源)
        for 控制器 in list(活['controllers'].values()):
            try:#一个源的预热失败不能拆掉登记
                控制器.sourceAdded(源)
            except Exception as 错误:
                自身.ctx.日志.错误('[ui-input-trigger] source "'+str(源.触发字符)+str(源.源名)+'" late-registration setup failed:',错误)

        def 拆除():
            '从名册拿掉，并让还开着它的菜单丢掉这一组'
            位置=-1
            下标=0
            while 下标<len(活['sources']):
                if 活['sources'][下标] is 源:#按对象身份，不是按名字
                    位置=下标
                    break
                下标+=1
            if 位置<0:
                return
            活['sources'].pop(位置)
            for 控制器 in list(活['controllers'].values()):
                控制器.sourceRemoved(源)

        return 拆除

    def sessionOf(自身,作用域:上下文)->触发控制器:
        '这场会话的控制器。作用域必须还指着保留中的那一代'
        会话面=自身.会话面()
        会话=会话面.sessionOf(作用域)
        绑定=None if 会话 is None else 会话面.binding(会话.sessionId)
        if 绑定 is None or 绑定.session is not 会话:#不是还留着的那一代
            raise 输入触发错误('slash.sessionOf requires a retained Session scope')
        活=自身.活
        已有=活['controllers'].get(绑定)
        if 已有 is not None:
            return 已有
        def 排序键(项:触发源记录)->int:
            '没有 order 时按 0。小的排在上面'
            序=项.顺序
            if 序 is None:
                return 0
            return 序

        def 按触发(触发符:str)->list:
            '这个字符的源，按 order 排，登记顺序保留'
            筛=[]
            for 项 in 活['sources']:
                if 项.触发字符==触发符:
                    筛.append(项)
            筛.sort(key=排序键)
            return 筛

        def 全部()->list:
            '全部源，保持登记顺序'
            return 活['sources']

        #控制器按稳定绑定各一份，跟着作用域拆
        控制器=触发控制器({
            'actx':绑定.ctx,
            'sessionId':绑定.sessionId,
            'roster':{'sources':按触发,'all':全部},
            '服务':自身,
        })
        活['controllers'][绑定]=控制器

        def 随作用域拆()->可调用:
            '作用域结束时拆掉控制器'
            def 摘掉():
                '拆控制器，并从表里拿掉'
                控制器.dispose()
                if 活['controllers'].get(绑定) is 控制器:#还是这一份
                    del 活['controllers'][绑定]

            return 摘掉

        绑定.ctx.副作用(随作用域拆,'slash: session controller')#跟作用域走
        return 控制器

    def 会话面(自身)->会话存储:
        '取会话服务。还没有就抛出'
        会话=自身.ctx.获取服务('sessions')
        if 会话 is None:
            raise 输入触发错误('ui-input-trigger: sessions service unavailable')
        return 会话
