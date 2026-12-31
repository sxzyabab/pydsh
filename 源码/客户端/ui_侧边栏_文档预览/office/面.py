from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .存储 import Office存储

__all__=['office面']

def office面(读取:可调用,描述失败:可调用)->可调用:
    '把 Office 读取绑到存储方法，不把 Remote 交给组件'
    def 工厂(_会话标识:object,存储:Office存储)->dict:
        '按这一会话的存储交出 load'
        def 加载(标签标识:object,修订:object,文件:dict,信号:object,已载:可调用,失败:可调用):
            '读成功就完成并回调已载，否则记失败并回调失败'
            存储.加载中(标签标识,修订)
            try:
                结果=读取(文件,信号)
            except Exception as 错误:
                消息=错误.args[0] if len(错误.args)>0 else str(错误)
                存储.失败(标签标识,修订,{'code':'gateway/internal','message':描述失败({'message':消息})})
                失败()
                return
            if isinstance(结果,dict) and 结果.get('ok'):
                存储.完成(标签标识,修订,结果['value'])
                已载(结果['value']['version'])
            else:
                错=结果.get('error') if isinstance(结果,dict) else None
                码=错.get('code') if isinstance(错,dict) else 'gateway/internal'
                存储.失败(标签标识,修订,{'code':码,'message':描述失败(错 if 错 is not None else {'message':str(结果)})})
                失败()
        return {'load':加载}
    return 工厂
