'按凭据划分的 /models 缓存：单飞加载、后台刷新，并保留最近一次成功结果。范围是端点加凭据摘要，飞行是这一次还没落定的加载'
import hashlib,threading#凭据摘要与加载完成
from dataclasses import dataclass as 数据类
from ...工具.超时 import 截止#列举截止
from .列举 import 列举超时码

__all__=('账号模型目录','账号视图')#仅中文公开名

@数据类(frozen=True)
class 账号视图:
    '当前范围的登录态与列出'
    已登录:bool
    列举:object

class 账号模型目录:
    '每个端点与凭据对有自己的范围'
    def __init__(自身,依赖):
        '依赖含 settings、token、load、now、info、warn'
        自身.依赖=依赖
        自身.范围=None
        自身.列举=None#最近一次成功列出
        自身.落定时刻=None
        自身.飞行=None
        自身.失败中=False#连续失败只警告一次
        自身.已关=False

    def 读取当前视图(自身):#不碰输入输出
        '返回当前范围的登录态与列出'
        return 账号视图(自身.范围 is not None,自身.列举)

    def 解析视图(自身):
        """解析当前凭据的视图。一个范围的第一次访问等待其加载，请求截止限制这次加载；之后立刻返回，过期列出在后台刷新。
        返回该范围第一次加载落定后的视图
        """
        设置=自身.依赖['settings']()#每次重读
        令牌=自身.依赖['token'](设置['url'])
        if 自身.已关:#释放后不再换范围
            return 自身.读取当前视图()
        if 令牌 is None:#未登录
            范围=None
        else:#凭据摘要，不把令牌放进范围字符串
            原文=令牌.encode('utf-8') if type(令牌) is str else 令牌
            范围=设置['url']+'\n'+hashlib.sha256(原文).hexdigest()
        if 范围!=自身.范围:
            自身.重划范围(范围)
        if 令牌 is not None:
            if 自身.落定时刻 is None:
                完成=自身.开始加载(设置,令牌)
                完成.wait()
                return 自身.读取当前视图()
            if 自身.依赖['now']()-自身.落定时刻>=设置['maxAgeMs']:
                自身.开始加载(设置,令牌)#后台刷新，不等
        return 自身.读取当前视图()

    def 释放(自身):
        '释放后结果不再发表'
        自身.已关=True
        自身.世代+=1#使在飞结果作废

    def 重划范围(自身,范围):#换成另一个端点或凭据
        '清空上一范围的发表'
        自身.范围=范围
        自身.列举=None
        自身.落定时刻=None
        自身.飞行=None#不复用上一范围的单飞
        自身.失败中=False#失败串重新计
        自身.世代+=1#使上一范围的回调作废

    def 开始加载(自身,设置,令牌):
        '已有在飞加载则复用；失败也落定，连续失败只警告第一次'
        if 自身.飞行 is not None:
            return 自身.飞行
        自身.世代+=1
        世代=自身.世代#闭包代数
        限制=截止(设置['timeoutMs'],列举超时码)#到点只记超时
        完成=threading.Event()
        自身.飞行=完成
        def 加载列出():#后台加载，调用方可以选择等或不等
            '代数仍是这次才发表。失败保留上一份成功列出'
            try:
                列举=自身.依赖['load'](设置['url'],令牌,限制)
            except Exception as 错误:
                if 世代==自身.世代:
                    if not 自身.失败中:
                        回退='改用内置目录' if 自身.列举 is None else '保留上一次目录'#没有旧目录才回落内置
                        自身.依赖['warn']('model listing from '+设置['url']+' failed ('+str(错误)+'); '+回退)
                    自身.落定时刻=自身.依赖['now']()#失败也算落定，避免每次访问都等
                    自身.失败中=True
            else:
                if 世代==自身.世代:
                    自身.列举=列举
                    自身.落定时刻=自身.依赖['now']()
                    自身.失败中=False
                    自身.依赖['info']('model listing from '+设置['url']+' loaded '+str(len(列举.条目))+' model(s), skipped '+str(列举.跳过数)+' row(s)')
            限制.释放()
            if 自身.飞行 is 完成:
                自身.飞行=None#允许下一次
            完成.set()#放开正在等的访问
        threading.Thread(target=加载列出,daemon=True).start()#不挡住发布视图的调用
        return 完成#第一次访问用它等这次加载结束
