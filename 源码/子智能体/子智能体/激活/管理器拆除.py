'子智能体管理器的拆除面：排空、等待、结算观察与关闭事务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy from ....模型后端.llm import 异常工具
lazy from .激活操作 import 激活工具
lazy from ..派生.描述符播种 import 子智能体消息
lazy from ..异常 import 子智能体无权, 子智能体拆除失败
lazy from .管理器数据 import 关闭票, 门闩工具, 会话头工具,驻留激活
lazy from ..类型.类型 import 子智能体结果

__all__=['管理器拆除面']

class 管理器拆除面:
    '排空、结算观察与关闭'

    def 排空(自身):
        '关闭准入，等已准入物化发布或回滚，再按子优先拆除活激活'
        自身._排空中=True
        for 物化项 in list(自身._物化中):
            门闩工具.读下(物化项.落定)
        被拥有=set()
        for 激活 in 自身._驻留.values():
            被拥有.update(激活.拥有的子)
        根列表=[激活 for 激活 in 自身._驻留.values() if 激活.子标识 not in 被拥有]
        自身._拆除根(根列表,'activation(s)')

    def 等待子体(自身,父智能体:object)->bool:
        '加入进行中的子体工作，空闲且收件箱只是停着的不挡住宿主完成。返回是否观察过工作'
        观察到=False
        while True:
            #谱系里还在物化的，以及不是父自己的后代激活
            待定=[物化项 for 物化项 in 自身._物化中 if 父智能体.id in 物化项.谱系]
            孩子们=[激活项 for 激活项 in 自身._驻留.values() if 激活工具.激活智能体(激活项) is not 父智能体 and 父智能体.id in 激活项.谱系]
            if any(激活项.种类=='local' and 激活项.句柄.智能体.状态!='idle' for 激活项 in 孩子们):
                观察到=True
            for 激活项 in 孩子们:
                if 激活项.种类=='local':
                    激活项.句柄.智能体.等到空闲()
            #外部、仍在关、还有子或停着的收件箱，各自等不同的门闩
            再等=[]
            for 激活项 in 孩子们:
                if 激活项.种类=='external' or 激活项.关闭中 is not None:
                    再等.append(('吞',激活项.结果门))
                    continue
                if 激活项.句柄.智能体.状态!='idle':
                    观察到=True
                    激活项.句柄.智能体.等到空闲()
                    continue
                if len(激活项.拥有的子)>0:
                    if any(标识 not in 自身._驻留 for 标识 in 激活项.拥有的子):
                        再等.append(('等',激活项.刷新门闩))
                    continue
                收件箱=激活项.句柄.智能体.inbox
                if 激活项.失败于 is None and (len(收件箱.下一轮队列)>0 or len(收件箱.下一步队列)>0):
                    continue
                再等.append(('竞速',[激活项.结果门,激活项.刷新门闩]))
            for 物化项 in 待定:
                再等.append(('等',物化项.落定))
            #这一轮没有等待时，看循环期间有没有新后代
            if len(再等)==0:
                新物化=any(父智能体.id in 物化项.谱系 and 物化项 not in 待定 for 物化项 in 自身._物化中)
                新孩子=any(
                    激活工具.激活智能体(激活项) is not 父智能体 and 父智能体.id in 激活项.谱系 and 激活项 not in 孩子们
                    for 激活项 in 自身._驻留.values()
                )
                if 新物化 or 新孩子:
                    continue
                return 观察到
            观察到=True
            for 种类,门 in 再等:
                if 种类=='竞速':
                    门闩工具.等到任一(门)
                elif 种类=='吞':
                    门闩工具.等到(门)
                else:
                    门闩工具.读下(门)

    def 排空后代(自身,父列表:list):
        '停掉精确活宿主父之下的受管子孙'
        #只对仍是精确活父的根关闭准入
        根集=[活父 for 活父 in 父列表 if 自身._上下文.agents.获取(活父.id) is 活父]
        if len(根集)==0:
            return
        for 根智能体 in 根集:
            自身._关闭成员(根智能体).add(根智能体.id)
        #谱系落在这些根下的激活和物化都记进截止
        目标=[]
        for 激活 in list(自身._驻留.values()):
            孩子=激活工具.激活智能体(激活)
            谱系=自身._活谱系(孩子 if 孩子 is not None else 激活.父智能体)
            主人=[根智能体 for 根智能体 in 根集 if 孩子 is not 根智能体 and 根智能体.id in 激活.谱系]
            if len(主人)==0:
                continue
            目标.append(激活)
            for 主人项 in 主人:
                成员=自身._关闭成员(主人项)
                if 孩子 is not None:
                    成员.add(孩子.id)
                成员.update(谱系)
        物化=[]
        for 物化项 in list(自身._物化中):
            主人=[根智能体 for 根智能体 in 根集 if 根智能体.id in 物化项.谱系]
            for 主人项 in 主人:
                自身._关闭成员(主人项).update(物化项.谱系)
            if len(主人)>0:
                物化.append(物化项)
        #先拆一次，失败留给拆根汇总；物化落定后再拆没有主人的根
        被拥有=set()
        for 激活 in 目标:
            被拥有.update(激活.拥有的子)
        目标根=[激活 for 激活 in 目标 if 激活.子标识 not in 被拥有]
        for 激活 in 目标:
            try:
                自身.拆除(激活)
            except BaseException:#失败由拆根再抛
                pass
        for 物化项 in 物化:
            门闩工具.读下(物化项.落定)
        自身._拆除根(目标根,'scoped activation(s)')

    def 排空子体(自身,父智能体:object,子标识列表:list):
        '释放一个精确活父选中的驻留直接子'
        if 自身._上下文.agents.获取(父智能体.id) is not 父智能体:
            raise 子智能体无权('拆除所选子体需要那个仍在活动的精确父智能体')
        目标=[]
        for 子标识 in dict.fromkeys(子标识列表):
            激活=自身._驻留.get(子标识)
            if 激活 is None:
                continue
            if 激活.父智能体.id!=父智能体.id or 父智能体.id not in 激活.谱系:
                raise 子智能体无权(
                    '子智能体 "'+str(子标识)+'" 不是智能体 "'+str(父智能体.id)+'" 的直接子体',
                )
            目标.append(激活)
        for 激活 in 目标:
            try:
                自身.拆除(激活)
            except BaseException:#失败由拆根再抛
                pass
        自身._拆除根(目标,'selected activation(s)')

    def 拆除(自身,激活:驻留激活)->object:
        '经记忆化的关闭事务停止并释放一个激活'
        return 自身._关闭(激活,自身._造完成拆除(激活,True))

    def _造完成拆除(自身,激活:驻留激活,停止:bool)->可调用:
        '造这一次激活的释放入口；关闭事务按同一份记忆化结果共享'
        def 释放()->object:
            '同步传播停止并释放'
            return 自身._完成拆除(激活,停止)
        return 释放

    def _关闭(自身,激活:驻留激活,释放:可调用)->object:
        '同步关闭准入，并共享同一次释放'
        if 激活.关闭中 is not None:
            return 门闩工具.读下(激活.关闭中)
        完成=门闩工具.新门闩()
        激活.关闭中=完成
        try:
            值=释放()
        except BaseException as 错误:
            门闩工具.写入(完成,错误=错误)
            raise
        门闩工具.写入(完成,值)
        return 值

    def _拆除根(自身,根列表:list,失败主语:str):
        '拆除互不依赖的根，全部结束后再报告失败'
        if len(根列表)==0:
            return
        失败们=[]
        for 激活 in 根列表:
            try:
                自身.拆除(激活)
            except BaseException as 错误:
                失败们.append(错误)
        if len(失败们)>0:
            raise 子智能体拆除失败(
                str(len(失败们))+' 个'+失败主语+'的子智能体拆除失败：'
                +'; '.join(门闩工具.失败消息(错误项) for 错误项 in 失败们),
            )

    def _观察本地结算(自身,激活:驻留激活):
        '跟着一个本地激活直到自然结算。观察在后台线程，不堵住发布'
        def 跑():
            '空闲后在锁里决定等、重试或关闭'
            def 结算检查()->str:
                '读这一轮结算状态'
                return 自身._结算状态(激活,空闲观察)
            def 维护(_信号:object):
                '维护窗口里开始自然关闭'
                自身._关闭(激活,自身._造完成拆除(激活,False))
            def 决定()->str|关闭票:
                '锁内做最后决定：仍就绪且序号未变才占用维护窗口'
                状态=自身._结算状态(激活,空闲观察)
                if 状态!='ready':
                    return 状态
                if 会话头工具.序号(激活.句柄.智能体.session)!=最终序号:
                    return 'retry'
                try:
                    激活.句柄.智能体.执行维护(维护)
                except BaseException:#空闲阶段已被占用
                    return 'retry'
                return 关闭票(激活.关闭中)
            while True:
                #空闲失败或已经在关就停；否则在锁里读这一轮状态
                try:
                    激活.句柄.智能体.等到空闲()
                except BaseException as 错误:
                    自身._报告拆除失败(激活,错误)
                    return
                if 激活.关闭中 is not None:
                    return
                空闲观察=激活.刷新门闩
                try:
                    就绪=自身._锁.运行(激活.子标识,结算检查)
                except BaseException as 错误:
                    自身._报告拆除失败(激活,错误)
                    return
                if 就绪=='closed':
                    return
                if 就绪=='wait':
                    门闩工具.等到(空闲观察)
                    continue
                if 就绪=='retry':
                    continue
                #序号没变才占用维护窗口关闭；窗口被抢走就重试
                最终序号=会话头工具.序号(激活.句柄.智能体.session)
                自身._冲刷最终状态(激活)
                try:
                    尝试=自身._锁.运行(激活.子标识,决定)
                except BaseException as 错误:
                    自身._报告拆除失败(激活,错误)
                    return
                if isinstance(尝试,str):
                    if 尝试=='closed':
                        return
                    continue
                try:
                    门闩工具.读下(尝试.门闩)
                except BaseException as 错误:
                    自身._报告拆除失败(激活,错误)
                return
        threading.Thread(target=跑,daemon=True).start()

    def _报告拆除失败(自身,激活:驻留激活,错误:object):
        '自然结算观察结束后只报告一次拆除失败'
        自身._上下文.日志.警告('subagent "'+str(激活.子标识)+'" activation teardown failed: '+门闩工具.失败消息(错误))

    def _结算状态(自身,激活:驻留激活,观察:object)->str:
        '关闭准入前检查待处理输入和拥有的子'
        if 激活.关闭中 is not None:
            return 'closed'
        if 激活.刷新门闩 is not 观察:
            return 'retry'
        收件箱=激活.句柄.智能体.inbox
        if len(激活.拥有的子)>0:
            return 'wait'
        if 激活.失败于 is None and (len(收件箱.下一轮队列)>0 or len(收件箱.下一步队列)>0):
            return 'wait'
        return 'ready'

    def _完成拆除(自身,激活:驻留激活,停止:bool):
        '同步传播停止，释放前等后代启动回滚。失败直接抛出'
        #收口用捕获到的跑结果通知；拆除失败另算，不把子体记成成功
        自身._唤醒(激活)
        子标识=激活.子标识
        失败列表=[]
        跑结果=子智能体结果((),'error')
        结果失败=None
        外部拆除=None
        孩子=激活工具.激活智能体(激活)
        def 细节(错误:object)->str:
            '本地用错误链，外部只用外层文案'
            if 孩子 is None:
                return 门闩工具.失败消息(错误)
            return 异常工具.错误链(错误)
        def 收口():
            '摘登记、通知父、结算观察者，再按拆除失败拒绝'
            失败=None
            if len(失败列表)==1:
                失败=失败列表[0]
            elif len(失败列表)>1:
                失败=子智能体拆除失败(
                    '子智能体 "'+str(子标识)+'" 的激活拆除在 '+str(len(失败列表))+' 处边界失败：'
                    +'; '.join(细节(错误项) for 错误项 in 失败列表),
                    原因=失败列表,
                )
            自身._驻留.pop(子标识,None)
            激活.释放槽()
            终态=跑结果 if 失败 is None else 子智能体结果((),'error')#拆除失败不算子体成功
            自身._通知结算(激活,跑结果)#通知用捕获到的跑结果
            自身._放开所有权(子标识)
            激活.观察者.结算(终态)
            if 结果失败 is None:
                门闩工具.写入(激活.结果门,跑结果)
            else:
                门闩工具.写入(激活.结果门,错误=结果失败)
            if 失败 is not None:
                raise 失败
        def 拆句柄():
            '拆本地句柄或外部跑'
            try:
                if 激活.种类=='local':
                    激活.句柄.拆除()
                elif 外部拆除 is None:
                    激活.运行句柄.销毁()
            except BaseException as 错误:
                失败列表.append(子智能体拆除失败(
                    '子智能体 "'+str(子标识)+'" 的激活句柄释放失败：'+细节(错误),
                    原因=错误,
                ))
            收口()
        def 跑好了(值:object):
            '跑结果兑现'
            nonlocal 跑结果
            跑结果=值
            拆句柄()
        def 跑坏了(错误:object):
            '跑结果或停止失败'
            nonlocal 结果失败
            结果失败=错误
            失败列表.append(子智能体拆除失败(
                'subagent "'+str(子标识)+'" activation teardown failed: '+细节(错误),
                原因=错误,
            ))
            拆句柄()
        #外部要停时先销毁再等结果；本地交给停止后捕获
        try:
            if 激活.种类=='external':
                if 停止:
                    try:
                        激活.运行句柄.销毁()#有的后端要先销毁才给出结果
                        外部拆除=True
                    except BaseException:#已经试过销毁，句柄阶段不要再拆
                        外部拆除=True
                门=激活.运行句柄.result
                try:
                    值=门.result()
                except BaseException as 错误:
                    跑坏了(错误)
                else:
                    if type(值) is dict:
                        值=子智能体结果.从原始(值)
                    跑好了(值)
            else:
                自身._停止本地后捕获(激活,停止,跑好了,跑坏了,失败列表)
        except BaseException as 错误:
            跑坏了(错误)

    def _停止本地后捕获(自身,激活:驻留激活,停止:bool,成功:可调用,失败:可调用,失败列表:list):
        '本地停止时先拆子孙并等到空闲，再捕获结果'
        if not 停止:
            try:
                成功(激活工具.捕获本地结果(激活))
            except BaseException as 错误:
                失败(错误)
            return
        #先拆活着的子并等还在物化的后代，失败记下来但不盖住跑结果
        孩子们=[自身._驻留[标识] for 标识 in 激活.拥有的子 if 标识 in 自身._驻留]
        待定=[物化项 for 物化项 in 自身._物化中 if 激活.句柄.智能体.id in 物化项.谱系]
        原因们=[]
        for 孩子 in 孩子们:
            try:
                自身.拆除(孩子)
            except BaseException as 错误:
                原因们.append(错误)
        for 物化项 in 待定:
            try:
                门闩工具.读下(物化项.落定)
            except BaseException as 错误:
                原因们.append(错误)
        if len(原因们)>0:
            失败列表.append(子智能体拆除失败(
                'subagent "'+str(激活.子标识)+'" child teardown failed: '+'; '.join(门闩工具.失败消息(错误项) for 错误项 in 原因们),
            ))
        #空闲并冲刷之后再捕获；空闲失败算跑失败
        try:
            激活.句柄.智能体.等到空闲()
        except BaseException as 错误:
            失败(错误)
            return
        自身._冲刷最终状态(激活)
        try:
            成功(激活工具.捕获本地结果(激活))
        except BaseException as 错误:
            失败(错误)

    def _通知结算(自身,激活:驻留激活,终态:子智能体结果):
        '清理之后把捕获到的执行结果交给耐久直接父'
        if not 激活.已宣布 or 激活.投递=='caller':
            return
        try:
            父智能体=自身._上下文.agents.获取(激活.父智能体.id)
            if 父智能体 is not 激活.父智能体:
                return
            消息=子智能体消息.创建结算消息(激活.子标识,终态,激活工具.激活智能体(激活) is not None)
            if 自身._关闭拆除于(父智能体) is not None:
                父智能体.注入(消息)#排空时注入，不唤醒
                return
            自身._醒着发送(父智能体,消息,'queue' if 父智能体.状态=='idle' else 'steer')
        except BaseException as 错误:
            自身._上下文.日志.警告(
                '子智能体 "'+str(激活.子标识)+'" 的结算通知没有送达其父体：'+异常工具.错误链(错误),
            )

    def _冲刷最终状态(自身,激活:驻留激活):
        '自然结算关闭准入前尽力做最后一次会话冲刷。失败只警告'
        try:
            会话表=激活.句柄.智能体.ctx.sessions
            会话表.flush(激活.句柄.智能体.session)
        except BaseException as 错误:#没有 flush 或冲刷失败都只警告
            自身._冲刷失败(激活,错误)

    def _冲刷失败(自身,激活:驻留激活,错误:object):
        '冲刷失败只警告，恢复时持久化状态可能旧或缺'
        自身._上下文.日志.警告(
            '子智能体 "'+str(激活.子标识)+'" 尽力而为的最终会话刷写失败；'
            +'恢复时持久状态可能不可用或已过期：'+异常工具.错误链(错误),
        )
