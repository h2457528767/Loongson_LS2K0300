FC       = gfortran
FFLAGS   = -O3 -march=native -Wall -Wextra -std=f2018 -ffree-line-length-none
DBGFLAGS = -O0 -g -Wall -Wextra -fcheck=all \
           -ffpe-trap=invalid,zero,overflow -fbacktrace

TARGET = jc
OBJ    = mod_jc.o main.o
DATA   = jc_coh25.dat jc_coh100.dat jc_fock25.dat jc_thermal25.dat jc_pn.dat

all: $(TARGET)

$(TARGET): $(OBJ)
	$(FC) $(FFLAGS) -o $@ $(OBJ)

mod_jc.o: mod_jc.f90
	$(FC) $(FFLAGS) -c $< -o $@

main.o: main.f90 mod_jc.o
	$(FC) $(FFLAGS) -c $< -o $@

$(DATA): $(TARGET)
	./$(TARGET)

run: $(TARGET)
	./$(TARGET)

verify: $(TARGET)
	./$(TARGET) --verify

plot: $(DATA)
	python3 scripts/plot.py

plot-save: $(DATA)
	python3 scripts/plot.py --save

debug:
	$(FC) $(DBGFLAGS) mod_jc.f90 main.f90 -o $(TARGET)_dbg
	@echo "debug build -> ./$(TARGET)_dbg"

clean:
	rm -f *.o *.mod $(TARGET) $(TARGET)_dbg $(DATA) *.png

.PHONY: all run verify plot plot-save debug clean
