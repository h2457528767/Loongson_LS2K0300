!-----------------------------------------------------------------------
! mod_jc.f90 -- Jaynes-Cummings 模型：量子振荡的塌缩与复苏
!
!   H_I = hbar*g*(a^+ sigma_- + a sigma_+)      (共振, RWA, 相互作用绘景)
!
!   初始态 |e> ⊗ |psi_field>,  |psi_field> = sum_n c_n |n>
!   原子反转  W(t) = <sigma_z> = sum_n p_n cos(2 g sqrt(n+1) t)
!   其中 p_n = |c_n|^2 为光子数分布
!-----------------------------------------------------------------------
module mod_jc
  implicit none
  private
  public :: dp, pi, jc_params, build_pn, inversion, t_collapse, t_revival, &
            rk4_verify

  integer, parameter :: dp = kind(1.0d0)
  real(dp), parameter :: pi = 3.14159265358979323846_dp

  type :: jc_params
     real(dp) :: nbar  = 25.0_dp    ! 平均光子数
     real(dp) :: g     = 1.0_dp     ! 耦合强度（取 g 为频率单位）
     integer  :: nmax  = 200        ! Fock 空间截断
     integer  :: state = 1          ! 1=相干态 2=Fock态 3=热态
     integer  :: nfock = 25         ! Fock 态光子数
  end type jc_params

contains

  !> 构造光子数分布 p_n
  subroutine build_pn(p, pn)
    type(jc_params), intent(in)  :: p
    real(dp),        intent(out) :: pn(0:p%nmax)
    integer  :: n
    real(dp) :: norm

    select case (p%state)
    case (1)   ! 相干态：泊松分布  p_n = e^{-nbar} nbar^n / n!
       do n = 0, p%nmax
          pn(n) = exp(-p%nbar + real(n,dp)*log(p%nbar) &
                      - log_gamma(real(n+1,dp)))
       end do
    case (2)   ! Fock 态：单光子数
       pn = 0.0_dp
       if (p%nfock >= 0 .and. p%nfock <= p%nmax) pn(p%nfock) = 1.0_dp
    case (3)   ! 热态：Bose-Einstein  p_n = nbar^n / (nbar+1)^{n+1}
       do n = 0, p%nmax
          pn(n) = exp(real(n,dp)*log(p%nbar/(p%nbar + 1.0_dp)) &
                      - log(p%nbar + 1.0_dp))
       end do
    case default
       pn = 0.0_dp
       pn(0) = 1.0_dp
    end select

    ! 截断归一化
    norm = sum(pn)
    if (norm > 0.0_dp) pn = pn/norm
  end subroutine build_pn

  !> 原子反转 W(t) = sum_n p_n cos(2 g sqrt(n+1) t)
  pure function inversion(t, p, pn) result(w)
    real(dp),        intent(in) :: t
    type(jc_params), intent(in) :: p
    real(dp),        intent(in) :: pn(0:p%nmax)
    real(dp) :: w
    integer  :: n

    w = 0.0_dp
    do n = 0, p%nmax
       if (pn(n) > 1.0e-30_dp) then
          w = w + pn(n)*cos(2.0_dp*p%g*sqrt(real(n+1,dp))*t)
       end if
    end do
  end function inversion

  !> 塌缩时间 t_c = sqrt(2)/g
  pure function t_collapse(p) result(tc)
    type(jc_params), intent(in) :: p
    real(dp) :: tc
    tc = sqrt(2.0_dp)/p%g
  end function t_collapse

  !> 复苏时间 t_R = 2 pi sqrt(nbar)/g
  pure function t_revival(p) result(tr)
    type(jc_params), intent(in) :: p
    real(dp) :: tr
    tr = 2.0_dp*pi*sqrt(p%nbar)/p%g
  end function t_revival

  !> 用 RK4 直接积分薛定谔方程，与解析解对比
  subroutine rk4_verify(p, pn, t_end, dt, max_err, nstep)
    type(jc_params), intent(in)  :: p
    real(dp),        intent(in)  :: pn(0:p%nmax)
    real(dp),        intent(in)  :: t_end, dt
    real(dp),        intent(out) :: max_err
    integer,         intent(out) :: nstep
    complex(dp), allocatable :: psi(:), k1(:), k2(:), k3(:), k4(:), tmp(:)
    real(dp) :: t, w_num, w_exa
    integer  :: n, istep, ndim

    ndim = 2*(p%nmax+1)
    allocate(psi(0:ndim-1), k1(0:ndim-1), k2(0:ndim-1), k3(0:ndim-1), &
             k4(0:ndim-1), tmp(0:ndim-1))

    ! 初值：psi(2n)=|e,n> 振幅 = sqrt(p_n), psi(2n+1)=|g,n> = 0
    psi = (0.0_dp, 0.0_dp)
    do n = 0, p%nmax
       psi(2*n) = cmplx(sqrt(max(pn(n), 0.0_dp)), 0.0_dp, dp)
    end do

    nstep   = nint(t_end/dt)
    t       = 0.0_dp
    max_err = 0.0_dp

    do istep = 1, nstep
       call rhs_jc(psi, p, k1)
       tmp = psi + (0.5_dp*dt)*k1
       call rhs_jc(tmp, p, k2)
       tmp = psi + (0.5_dp*dt)*k2
       call rhs_jc(tmp, p, k3)
       tmp = psi + dt*k3
       call rhs_jc(tmp, p, k4)
       psi = psi + (dt/6.0_dp)*(k1 + 2.0_dp*k2 + 2.0_dp*k3 + k4)
       t   = t + dt

       w_num = 0.0_dp
       do n = 0, p%nmax
          w_num = w_num + abs(psi(2*n))**2 - abs(psi(2*n+1))**2
       end do
       w_exa  = inversion(t, p, pn)
       max_err = max(max_err, abs(w_num - w_exa))
    end do

    deallocate(psi, k1, k2, k3, k4, tmp)
  end subroutine rk4_verify

  !> 复数态矢量的右端项  d psi/dt = -i H_I psi
  pure subroutine rhs_jc(psi, p, dpsi)
    complex(dp),     intent(in)  :: psi(0:)
    type(jc_params), intent(in)  :: p
    complex(dp),     intent(out) :: dpsi(0:)
    integer  :: n
    real(dp) :: om

    dpsi = (0.0_dp, 0.0_dp)
    do n = 0, p%nmax
       ! d e_n/dt = -i g sqrt(n+1) g_{n+1}
       if (n < p%nmax) then
          om = p%g*sqrt(real(n+1,dp))
          dpsi(2*n) = -cmplx(0.0_dp, om, dp)*psi(2*(n+1)+1)
       end if
       ! d g_n/dt = -i g sqrt(n) e_{n-1}
       if (n > 0) then
          om = p%g*sqrt(real(n,dp))
          dpsi(2*n+1) = -cmplx(0.0_dp, om, dp)*psi(2*(n-1))
       end if
    end do
  end subroutine rhs_jc

end module mod_jc
