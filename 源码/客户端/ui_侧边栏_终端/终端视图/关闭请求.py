'未完成的关闭请求在刷新后还在。和已经去掉的侧栏标签无关'
from __future__ import annotations
lazy import json
lazy import re
lazy from .命令解释器偏好 import 存储工具,日志工具

__all__=['终端关闭请求']

前缀='dsh.terminal.close.v1.'#每个请求自己的键，别的窗口盖不掉
身份形态=re.compile(r'^[\w-]{1,128}\Z',re.ASCII)


class 终端关闭请求:
    '每个请求单独一个存储键，别的窗口不能盖掉它的清理'
    def __init__(自身):
        '先只留内存。页面挂上后再从存储收回'
        自身._请求={}#身份到请求

    def 载入存储(自身):
        '从这一页的存储收回还没被宿主确认的关闭'
        try:#没有存储就只留内存
            存储=存储工具.当前存储()
            if 存储 is None:#后台调用或没有页
                return
            长度=存储['length']
            序号=0
            while 序号<长度:
                存储键=存储.key(序号)
                序号+=1
                if 存储键 is not None and str(存储键).startswith(前缀):
                    自身._载入(str(存储键))
        except Exception as 错误:#恢复失败只记日志
            日志工具.记日志('终端清理恢复失败：',错误)

    def 未完成(自身)->list:
        '还在等宿主确认的请求'
        return list(自身._请求.values())#交回拷贝，调用方改不了表

    def 保存(自身,请求:dict):
        '先记下清理，再允许摘掉标签'
        自身._请求[请求['id']]=请求
        存储=存储工具.当前存储()
        if 存储 is None:#后台调用没有页
            return
        try:#存储失败仍留在内存
            存储.setItem(前缀+请求['id'],json.dumps(请求,ensure_ascii=False))#跨刷新
        except Exception as 错误:
            日志工具.记日志('终端清理保存失败：',错误)

    def 移除(自身,标识:str):
        '宿主确认后从内存和存储忘掉'
        自身._请求.pop(标识,None)
        存储=存储工具.当前存储()
        if 存储 is None:#后台调用没有页
            return
        try:#存储失败不把请求加回来
            存储.removeItem(前缀+标识)
        except Exception as 错误:
            日志工具.记日志('终端清理保存失败：',错误)

    def _载入(自身,存储键:str):
        '非法记录丢掉并记日志'
        存储=存储工具.当前存储()
        if 存储 is None:#后台调用没有页
            return
        try:
            原始=存储.getItem(存储键)
            if 原始 is None:#键还在序号里，值已经没了
                return
            解析=json.loads(原始)
            if not isinstance(解析,dict):#持久化正文必须是对象
                raise RuntimeError('终端清理请求无效')
            会话=解析.get('sessionId')
            标识=解析.get('id')
            标题=解析.get('title')
            #持久化里会话、身份、标题都要合法，并且键要和身份对上
            会话合法=isinstance(会话,str) and len(会话)>0
            身份合法=isinstance(标识,str) and 身份形态.match(标识) is not None
            标题合法=isinstance(标题,str)
            if not 会话合法 or not 身份合法 or not 标题合法 or 存储键!=前缀+标识:
                raise RuntimeError('终端清理请求无效')
            自身._请求[标识]=解析
        except Exception as 错误:#这一条坏了就跳过
            日志工具.记日志('终端清理恢复失败：',错误)
