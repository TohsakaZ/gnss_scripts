#-*- coding:utf-8 -*-

import logging
from functools import wraps

def repeat_decorator(num = 3):
    def decorator(func):
        @wraps(func)
        def wrapped(*args,**kwargs):
            for i in range(num):
                try:
                    func(*args,**kwargs) 
                except Exception as e:
                    if i == num-1:
                        raise e
                    else:
                        logging.warning(f"Catch Excpetion: Repeat {i+1}")
                        continue
                else:
                    break

        return wrapped 
    return decorator 


def process_logger_decorator(mylogger,process_name):
    def decorator(func):
        @wraps(func) 
        def wrapped(*args,**kwargs):
            mylogger.info(f"Begin {process_name}........")
            try:
                func(*args,**kwargs)
            except Exception as e:
                mylogger.exception(f"{process_name} Run Error!! which caused by "+str(e)) 
                raise e
            mylogger.info(f"{process_name}: Normal End!")
        return wrapped
    return decorator
        
 

