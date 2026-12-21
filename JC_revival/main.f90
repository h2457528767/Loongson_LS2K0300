!-----------------------------------------------------------------------
! main.f90 -- JC 模型塌缩/复苏：4 工况扫描 + RK4 验证模式
!
!   用法: ./jc            生成 4 个工况数据 + 光子数分布
!         ./jc --verify   用 RK4 积分验证解析解
!-----------------------------------------------------------------------
program jc_main
  use mod_jc
  implicit none

  type(jc_params) :: p
  real(dp), allocatable :: pn(:)
  real(dp) :: t, t_end, dt, w, tc, tr
  integer  :: iu, istep, nstep, icase
  character(len=64) :: arg, fname
  logical  :: verify

  verify = .false.
  if (command_argument_count() >= 1) then
     call get_command_argument(1, arg)
     if (trim(arg) == '--verify') verify = .true.
  end if

  if (verify) then
     call run_verify()
     stop
  end if

  write(*,'(A)') ' ===== Jaynes-Cummings: collapse & revival ====='
  write(*,'(A)') ' case  state      n/nbar   nmax     t_end       dt      file'
  write(*,'(A)') ' ---------------------------------------------------------------'

  do icase = 1, 4
     select case (icase)
     case (1)
        p%state = 1; p%nbar = 25.0_dp;  p%nmax = 200
        dt    = 0.002_dp
        t_end = 4.0_dp*t_revival(p)
        fname = 'jc_coh25.dat'
     case (2)
        p%state = 1; p%nbar = 100.0_dp; p%nmax = 400
        dt    = 0.002_dp
        t_end = 3.0_dp*t_revival(p)
        fname = 'jc_coh100.dat'
     case (3)
        p%state = 2; p%nfock = 25;      p%nmax = 200
        dt    = 0.002_dp
        t_end = 4.0_dp*2.0_dp*pi*sqrt(25.0_dp)
        fname = 'jc_fock25.dat'
     case (4)
        p%state = 3; p%nbar = 25.0_dp;  p%nmax = 600
        dt    = 0.002_dp
        t_end = 4.0_dp*2.0_dp*pi*sqrt(25.0_dp)
        fname = 'jc_thermal25.dat'
     end select

     if (allocated(pn)) deallocate(pn)
     allocate(pn(0:p%nmax))
     call build_pn(p, pn)

     select case (p%state)
     case (1)
        write(*,'(I4,2X,A,I6,I8,F10.3,F9.4,2X,A)') &
             icase, 'coherent ', int(p%nbar), p%nmax, t_end, dt, trim(fname)
     case (2)
        write(*,'(I4,2X,A,I6,I8,F10.3,F9.4,2X,A)') &
             icase, 'fock     ', p%nfock, p%nmax, t_end, dt, trim(fname)
     case (3)
        write(*,'(I4,2X,A,I6,I8,F10.3,F9.4,2X,A)') &
             icase, 'thermal  ', int(p%nbar), p%nmax, t_end, dt, trim(fname)
     end select

     nstep = nint(t_end/dt)
     open(newunit=iu, file=trim(fname), status='replace', action='write')
     write(iu,'(A)') '# t   W(t)'
     do istep = 0, nstep
        t = real(istep, dp)*dt
        w = inversion(t, p, pn)
        write(iu,'(2ES17.8)') t, w
     end do
     close(iu)

     tc = t_collapse(p)
     if (p%state == 1) then
        tr = t_revival(p)
        write(*,'(A,F8.3,A,F8.3,A)') '      t_c = ', tc, '   t_R = ', tr, ''
     else
        write(*,'(A,F8.3)') '      t_c = ', tc
     end if
  end do

  call dump_pn()

  write(*,'(A)') ' ---------------------------------------------------------------'
  write(*,'(A)') ' done. next: python3 scripts/plot.py'

contains

  !> RK4 验证：解析解 vs 直接积分
  subroutine run_verify()
    type(jc_params) :: pv
    real(dp), allocatable :: pnv(:)
    real(dp) :: err
    integer  :: ns

    pv%state = 1; pv%nbar = 25.0_dp; pv%nmax = 80; pv%g = 1.0_dp
    allocate(pnv(0:pv%nmax))
    call build_pn(pv, pnv)

    write(*,'(A)') ' --- RK4 verification (coherent, nbar=25, nmax=80) ---'
    call rk4_verify(pv, pnv, 10.0_dp, 5.0e-4_dp, err, ns)
    write(*,'(A,I0)')      ' RK4 steps         = ', ns
    write(*,'(A,ES12.4)')  ' max |W_num-W_exa| = ', err
    if (err < 1.0e-5_dp) then
       write(*,'(A)') ' PASS: RK4 agrees with analytic sum'
    else
       write(*,'(A)') ' WARN: deviation larger than expected'
    end if
    deallocate(pnv)
  end subroutine run_verify

  !> 输出相干态与热态的光子数分布（对比用）
  subroutine dump_pn()
    type(jc_params) :: pc, pt
    real(dp), allocatable :: pnc(:), pnt(:)
    integer :: iu, n, nmax_out

    pc%state = 1; pc%nbar = 25.0_dp; pc%nmax = 200
    pt%state = 3; pt%nbar = 25.0_dp; pt%nmax = 600
    allocate(pnc(0:pc%nmax), pnt(0:pt%nmax))
    call build_pn(pc, pnc)
    call build_pn(pt, pnt)

    nmax_out = 150
    open(newunit=iu, file='jc_pn.dat', status='replace', action='write')
    write(iu,'(A)') '# n   p_coherent    p_thermal'
    do n = 0, nmax_out
       write(iu,'(I5,2ES24.16E3)') n, pnc(n), pnt(n)
    end do
    close(iu)
    deallocate(pnc, pnt)
  end subroutine dump_pn

end program jc_main
