'界面侧设置读写的失败。与配置服务的 设置错误 分开：这里只影响界面这一次读写'
from __future__ import annotations
__all__=['界面设置错误','界面设置错误工具']


class 界面设置错误(Exception):
    '偏好没保存、路径为空、草稿不合模式时抛出。校验消息的路径前缀由 界面设置错误工具.抛校验失败 拼上'


class 界面设置错误工具:
    '按模式路径拼校验失败消息'

    @staticmethod
    def 抛校验失败(消息:str,路径:list|None=None):
        '按模式路径拼上前缀后抛出。前缀从 $ 起，对象键加点，数组下标加方括号'
        前缀='$'
        if 路径 is not None:
            for 段 in 路径:
                if isinstance(段,str):
                    前缀=前缀+'.'+段
                else:
                    前缀=前缀+'['+str(段)+']'
        if 前缀=='$':
            raise 界面设置错误(消息)
        raise 界面设置错误(前缀+' '+消息)
