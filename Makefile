URL   ?= http://localhost:11434
API   ?= ollama
MODEL ?= llama3.2:1b
CONC  ?= 1,2,4
REQS  ?= 8
HW    ?= unknown
PROMPT ?= prompts/short.txt

bench:
	python3 bench.py --url $(URL) --api $(API) --model $(MODEL) --concurrency $(CONC) \
	  --requests $(REQS) --prompt-file $(PROMPT) --hardware "$(HW)"

bench-long:
	$(MAKE) bench PROMPT=prompts/long.txt CONC=1 REQS=3

calc:
	python3 vram_calc.py --model 8B --dtype fp16 --ctx 8192 --users 10 --gpu L4
