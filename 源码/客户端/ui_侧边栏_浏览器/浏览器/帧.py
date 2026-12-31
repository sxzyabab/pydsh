from __future__ import annotations

__all__=['帧工具']


class 帧工具:
    '造还没有页面目标时的导航状态'

    @staticmethod
    def 空浏览器帧()->dict:
        '还没有页面目标时的导航状态'
        return {
            'target':None,
            'address':'empty',
            'loading':False,
            'canGoBack':False,
            'canGoForward':False,
            'error':None,
            'sandboxEnabled':None,
        }
