'对话框里的中继地址：草稿、连通、发布权限'
from __future__ import annotations
lazy import re
lazy import threading
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
__all__=['分享中继地址']

地址格式=re.compile(r'^https?://\S+$')


class 分享中继地址:
    '读、保存并检查所有者用来分享的中继地址'
    def __init__(自身,选项:object):
        '记下分享远程、会话和打开时带来的地址'
        自身.选项=选项 if isinstance(选项,dict) else {}
        自身.分享=自身.选项.get('shares')
        自身.会话标识=自身.选项.get('sessionId')
        自身.默认=自身.选项.get('defaultRelay') or ''
        自身.译函数=自身.选项.get('t')
        自身.变更=自身.选项.get('变更')
        自身.中继状态=None
        自身.草稿=自身.默认
        自身.已编辑=False
        自身.忙碌=False
        自身.错误=''
        自身.需再验证=False
        自身.连通='idle'
        自身.连通错误=''
        自身.权限='idle'
        自身.权限错误=''
        自身.测过地址=None
        自身.已停=False
        自身.有效中继=None
        自身.已命名=False
        自身.有效=自身.默认
        自身.检测中=False
        自身.同步()

    def 通知(自身):
        '状态变了就告诉对话框'
        自身.同步()
        if callable(自身.变更):
            自身.变更()

    def 同步(自身):
        '把派生字段收成属性'
        有效中继=None if 自身.中继状态 is None else 自身.中继状态.get('effective')
        自身.有效中继=有效中继
        自身.已命名=有效中继 is not None and 有效中继!=''
        自身.有效=自身.默认 if 有效中继 is None else 有效中继
        自身.检测中=自身.连通=='testing' or 自身.权限=='checking'

    def 停止(自身):
        '对话框关掉之后，迟到的读取不再发布'
        自身.已停=True

    def 草稿未保存(自身)->bool:
        '空字段不算改动。和正在生效的地址一样也不算'
        文本=自身.草稿.strip()
        return 文本!='' and 文本!=自身.有效

    def 编辑草稿(自身,草稿文本:str,要通知:bool=True):
        '所有者改过之后，宿主的回答不能再盖掉'
        自身.已编辑=True
        自身.草稿=草稿文本
        自身.错误=''
        自身.需再验证=False
        if 要通知:
            自身.通知()

    def 设置需再验证(自身,开关:object):
        '换过地址而且原先已登录时，提示要再登录'
        自身.需再验证=开关 is True
        自身.通知()

    def 重置权限(自身):
        '登录换成新凭据之后，旧的权限结果作废'
        自身.权限='idle'
        自身.权限错误=''
        自身.通知()

    def 跟上有效地址(自身):
        '没人改过的字段跟着宿主报的地址走'
        自身.同步()
        if 自身.已编辑 or 自身.有效=='':
            return
        if 自身.草稿!=自身.有效:
            自身.草稿=自身.有效

    def 测试连通(自身)->bool:
        '匿名问这一地址答不答应。传输失败才算不到'
        #没有生效地址就停在 idle
        if 自身.有效=='':
            自身.连通='idle'
            自身.连通错误=''
            自身.通知()
            return False

        #匿名探测。到不了是 unreachable
        自身.连通='testing'
        自身.连通错误=''
        自身.通知()
        try:
            探测=所有者分享工具.调用分享(自身.分享,'testRelay')
            成功,数据,_=所有者分享工具.读远程(探测)
            if 成功 is not True:
                自身.连通='unreachable'
                自身.连通错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
                自身.通知()
                return False
            明细=所有者分享工具.字段(数据,'error') or ''
            if 所有者分享工具.字段(数据,'ok') is True or 所有者分享工具.字段(数据,'httpReachable') is True:
                自身.连通='ok'
                自身.通知()
                return True
            自身.连通='unreachable'
            自身.连通错误=分享选项工具.获取文案(自身.译函数,'dialog.testFail') if 明细=='' else 明细
            自身.通知()
            return False
        except Exception:
            自身.连通='unreachable'
            自身.连通错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
            自身.通知()
            return False

    def 测试权限(自身)->bool:
        '问这一宿主能不能在生效地址上发布。到不了自己的宿主只警告'
        #先标成正在问
        自身.权限='checking'
        自身.权限错误=''
        自身.通知()

        #到不了只警告。中继拒绝才挡住
        try:
            探测=所有者分享工具.调用分享(自身.分享,'testPublish',{'sessionId':自身.会话标识})
            成功,数据,_=所有者分享工具.读远程(探测)
            if 成功 is not True:
                自身.权限='warn'
                自身.权限错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
                自身.通知()
                return True
            明细=所有者分享工具.字段(数据,'error') or ''
            if 所有者分享工具.字段(数据,'ok') is True:
                自身.权限='ok'
                自身.通知()
                return True
            if 所有者分享工具.字段(数据,'blocking') is True:
                自身.权限='blocked'
                自身.权限错误=分享选项工具.获取文案(自身.译函数,'dialog.permissionFailed') if 明细=='' else 明细
                自身.通知()
                return False
            自身.权限='warn'
            自身.权限错误=分享选项工具.获取文案(自身.译函数,'dialog.testWarn') if 明细=='' else 明细
            自身.通知()
            return True
        except Exception:
            自身.权限='warn'
            自身.权限错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
            自身.通知()
            return True

    def 也许测连通(自身):
        '宿主报出地址之后测一次。没保存的草稿不测'
        自身.同步()
        if 自身.已命名 is not True or 自身.草稿未保存() or 自身.测过地址==自身.有效:
            return
        自身.测过地址=自身.有效
        自身.测试连通()

    def 保存(自身,中继地址:str,身份:object):
        '存下所有者填的地址，再读宿主的回答'
        #正在存或地址不像网址就停
        if 自身.忙碌:
            return
        地址文本=中继地址.strip()
        if 地址格式.match(地址文本) is None:
            自身.错误=分享选项工具.获取文案(自身.译函数,'dialog.relayInvalid')
            自身.通知()
            return

        #写给宿主。非法地址和写失败分开报
        先前=自身.有效
        自身.忙碌=True
        自身.错误=''
        自身.通知()
        try:
            已存=所有者分享工具.调用分享(自身.分享,'setRelay',{'relayUrl':地址文本})
            成功,应答体,错误=所有者分享工具.读远程(已存)
            if 成功 is not True:
                错误代号=所有者分享工具.错误码(错误)
                if 错误代号=='liveshareShares/invalid-relay-url':
                    自身.错误=分享选项工具.获取文案(自身.译函数,'dialog.relayInvalid')
                else:
                    自身.错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
                return
            存下=所有者分享工具.字段(应答体,'effective') or 地址文本
            状态={'effective':存下}
            覆盖=所有者分享工具.字段(应答体,'override')
            if 覆盖 is not None:
                状态['override']=覆盖
            自身.中继状态=状态
            自身.草稿=存下
            自身.已编辑=False
            自身.测过地址=存下
            自身.连通='idle'
            自身.连通错误=''
            自身.权限='idle'
            自身.权限错误=''
            已验证=False
            刷新=None
            if isinstance(身份,dict):
                已验证=身份.get('verified') is True
                刷新=身份.get('refresh')

            #换了地址而且原先已登录就要再验证
            自身.需再验证=存下!=先前 and 已验证
            自身.同步()
            if callable(刷新):
                刷新()
            自身.测试连通()
        except Exception:
            自身.错误=分享选项工具.获取文案(自身.译函数,'dialog.hostUnavailable')
        finally:
            自身.忙碌=False
            自身.通知()

    def 启动(自身):
        '打开之后读宿主报的地址'
        def 装():
            '读失败就留着打开时带来的默认地址'
            if 自身.已停:
                return
            try:
                结果=所有者分享工具.调用分享(自身.分享,'relay')
            except Exception:
                return
            if 自身.已停:
                return
            成功,数据,_=所有者分享工具.读远程(结果)
            if 成功 is not True:
                return
            状态={}
            覆盖=所有者分享工具.字段(数据,'override')
            有效=所有者分享工具.字段(数据,'effective')
            if 覆盖 is not None:
                状态['override']=覆盖
            if 有效 is not None:
                状态['effective']=有效
            自身.中继状态=状态
            自身.跟上有效地址()
            自身.通知()
            自身.也许测连通()

        线程=threading.Thread(target=装)
        线程.daemon=True
        线程.start()
