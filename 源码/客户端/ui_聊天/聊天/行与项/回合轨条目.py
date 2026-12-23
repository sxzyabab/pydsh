from __future__ import annotations

__all__=['回合轨工具','空轨条目']#仅中文公开名

空轨条目=()#稳定空元组


class 回合轨工具:
    '已加载回合与大纲合成一条轨'
    @staticmethod
    def 大纲条目(值:object)->dict|None:
        'turn 与 seq 必须是非负整数，预览文字缺失时给空串。坏条目返回 None'
        if type(值) is not dict:
            return None
        回合=值['turn'] if 'turn' in 值 else None
        序号=值['seq'] if 'seq' in 值 else None
        if type(回合) is not int or 回合<0:#turn 无效，bool 也不是 int
            return None
        if type(序号) is not int or 序号<0:
            return None
        提示=值['prompt'] if 'prompt' in 值 else None
        回复=值['response'] if 'response' in 值 else None
        return {
            'turn':回合,
            'seq':序号,
            'prompt':提示 if type(提示) is str else '',
            'response':回复 if type(回复) is str else '',
        }

    @staticmethod
    def 列出大纲条目(大纲:object)->list:
        '投影缺席或不是列表时给空列表'
        if type(大纲) is list:
            return 大纲
        return []

    @staticmethod
    def 按回合号(项:dict)->int:
        '排序键：回合号'
        return 项['turn']

    @staticmethod
    def 合并回合轨条目(已加载:object,大纲:object)->tuple:
        '''把已加载的回合与大纲合成一条轨。
        两侧都有的回合保留已加载的锚，预览文字优先用已加载的非空值。
        结果按回合升序；两侧都没有时返回 空轨条目。
        '''
        #先按回合收下大纲
        按回合={}
        for 原始 in 回合轨工具.列出大纲条目(大纲):
            条目=回合轨工具.大纲条目(原始)
            if 条目 is None:
                continue
            按回合[条目['turn']]={
                'turn':条目['turn'],
                'prompt':条目['prompt'],
                'response':条目['response'],
                'anchor':{'kind':'unloaded','seq':条目['seq']},
            }

        #已加载盖住同回合，空预览才留大纲文字
        for 项 in 已加载 if type(已加载) in (list,tuple) else []:
            if type(项) is not dict:
                continue
            回合=项['turn'] if 'turn' in 项 else None
            if type(回合) is not int:
                continue
            预览=按回合[回合] if 回合 in 按回合 else None
            提示=项['prompt'] if 'prompt' in 项 else ''
            回复=项['response'] if 'response' in 项 else ''
            锚键=项['anchorKey'] if 'anchorKey' in 项 else None
            预提示=预览['prompt'] if 预览 is not None else ''
            预回复=预览['response'] if 预览 is not None else ''
            按回合[回合]={
                'turn':回合,
                'prompt':提示 if 提示!='' else 预提示,
                'response':回复 if 回复!='' else 预回复,
                'anchor':{'kind':'loaded','key':锚键},
            }
        if len(按回合)==0:
            return 空轨条目
        return tuple(sorted(按回合.values(),key=回合轨工具.按回合号))
