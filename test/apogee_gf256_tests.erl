%%%-------------------------------------------------------------------
%%% @author Aneesh Krishna
%%% @doc EUnit tests for apogee_gf256
%%% @end
%%%-------------------------------------------------------------------
-module(apogee_gf256_tests).
-include_lib("eunit/include/eunit.hrl").

gf256_inversion_test() ->
    lists:foreach(fun(A) ->
        Inv = apogee_gf256:inv(A),
        ?assertEqual(1, apogee_gf256:mult(A, Inv)),
        ?assertEqual(A, apogee_gf256:divide(A, 1))
    end, lists:seq(1, 255)).

gf256_distributive_test() ->
    A = 53,
    B = 127,
    C = 89,
    LHS = apogee_gf256:mult(A, apogee_gf256:add(B, C)),
    RHS = apogee_gf256:add(apogee_gf256:mult(A, B), apogee_gf256:mult(A, C)),
    ?assertEqual(LHS, RHS).

poly_arithmetic_test() ->
    P1 = [1, 2],       % x + 2
    P2 = [1, 3],       % x + 3
    Prod = apogee_gf256:poly_mult(P1, P2),
    %% (x + 2)(x + 3) = x^2 + (2^3)x + (2*3) in GF(256)
    ?assertEqual(3, length(Prod)),
    ?assertEqual(1, hd(Prod)).


%% Regression: the exp/log tables must be built once, not on every lookup.
%% persistent_term:get/2 evaluates its default eagerly, which used to rebuild
%% both tables on every mult/2 call and made Reed-Solomon encode time out.
tables_built_once_test() ->
    _ = apogee_gf256:mult(3, 7),
    MFA = {apogee_gf256, build_tables, 0},
    1 = erlang:trace_pattern(MFA, true, [call_count]),
    try
        _ = [apogee_gf256:mult(A, B) || A <- lists:seq(1, 40), B <- lists:seq(1, 40)],
        _ = [apogee_gf256:inv(A) || A <- lists:seq(1, 255)],
        {call_count, N} = erlang:trace_info(MFA, call_count),
        ?assertEqual(0, N)
    after
        erlang:trace_pattern(MFA, false, [call_count])
    end.
