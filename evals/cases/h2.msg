Split fee calculation and table-drive the fee tests

Pull the percentage-of-spend step into its own function and replace the two
fee tests with one parametrized test that also covers zero, rounding and the
cap boundary.
