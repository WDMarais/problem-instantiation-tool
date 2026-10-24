"""
Problem templates, one module per topic.

Each ``template_<id>(params, detail)`` turns an instance's params into a
``ProblemCard`` and is decorated ``@registers(problem)``; ``worksheets.generate``
imports every module here not starting with "_" and collects them into
``PROBLEMS``. ``_format`` holds the formatting helpers several topics share.
"""
